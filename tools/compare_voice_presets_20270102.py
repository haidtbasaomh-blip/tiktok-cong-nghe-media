from pathlib import Path
import json,hashlib,re,difflib,subprocess,wave
import numpy as np
from vieneu import Vieneu
from faster_whisper import WhisperModel
from importlib.metadata import version
assert version("vieneu")=="3.7.1"
out=Path("voice-samples");out.mkdir(exist_ok=True)
sentences=["Trước khi gửi, nhớ kiểm tra tài liệu.","Chuột không dây chưa bật công tắc.","Chữ trên trang này bỗng to quá.","Ngày và giờ phải được kiểm tra."]
voices=["Anh Khôi","Ngọc Huyền","Mạnh Dũng","Mai Anh"]
model=Vieneu(precision="int8")
available=model.list_preset_voices() if hasattr(model,"list_preset_voices") else None
assert available is not None,"PRESET_LIST_UNAVAILABLE"
roster=json.dumps(available,ensure_ascii=False,default=str)
(out/"preset-roster.json").write_text(roster+"\n",encoding="utf8")
asr=WhisperModel("medium",device="cpu",compute_type="int8",cpu_threads=2)
words=lambda x:re.findall(r"\w+",x.casefold())
rows=[]
for i,v in enumerate(voices):
    if v not in roster:
        rows.append({"voice":v,"status":"NOT_LISTED"});continue
    for j,sentence in enumerate(sentences):
        try:
            raw=np.asarray(model.infer(sentence,voice=v,temperature=.45),dtype="<f4").reshape(-1)
            assert len(raw)>48000 and np.isfinite(raw).all()
            # Preserve full synthesized waveform, no onset trim; direct independent PCM ASR.
            p=out/f"voice-{i+1}-{j+1}.wav"
            pcm=(np.clip(raw,-.95,.95)*32767).astype("<i2")
            with wave.open(str(p),"wb") as w:w.setparams((1,2,48000,0,"NONE",""));w.writeframes(pcm.tobytes())
            audio=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(p),"-ac","1","-ar","16000","-f","f32le","-"]),dtype="<f4").copy()
            seg,_=asr.transcribe(audio,language="vi",beam_size=5,vad_filter=False,condition_on_previous_text=False)
            transcript=" ".join(x.text for x in seg).strip()
            score=difflib.SequenceMatcher(None,words(sentence),words(transcript),autojunk=False).ratio()
            row={"voice":v,"sample":j+1,"expected":sentence,"transcript":transcript,"similarity":round(score,4),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"seconds":len(raw)/48000,"file":p.name,"status":"ASR_PASS" if score==1 else "ASR_HOLD","human_audition":False}
        except Exception as exc:row={"voice":v,"sample":j+1,"status":"ERROR","error":type(exc).__name__+": "+str(exc)[:200]}
        rows.append(row);print("VOICE_PRESET_SAMPLE",json.dumps(row,ensure_ascii=False),flush=True)
summary={v:{"samples_pass":sum(x.get("voice")==v and x.get("status")=="ASR_PASS" for x in rows),"total":4} for v in voices}
evidence={"sdk":"vieneu==3.7.1","license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","scope":"official bundled preset voices only, commercial synthetic audio permitted; no cloning","method":"full source waveform, independent PCM ASR; no human audition; review only","summary":summary,"rows":rows,"authorized_for_publication":False}
(out/"comparison.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print("VOICE_PRESET_COMPARISON",json.dumps(summary,ensure_ascii=False),flush=True)
