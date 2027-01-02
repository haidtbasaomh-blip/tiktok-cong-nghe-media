import hashlib,json,re,sys,subprocess,tempfile,unicodedata
from pathlib import Path
from difflib import SequenceMatcher
from faster_whisper import WhisperModel
import numpy as np
ROOT=Path("review/final-audio-20270102")
item=sys.argv[1]; m=json.loads((ROOT/"manifest.json").read_text())[ "items" ][item]
p=ROOT/(item+".m4a")
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())==m["audio_sha256"],"AUDIO_SHA_MISMATCH"
pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-map","0:a:0","-f","s16le","-acodec","pcm_s16le","-"])
pcm_hash=sha(pcm)
assert pcm_hash==m["pcm_sha256"],"PCM_MISMATCH_REVIEW"
subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(p),"-f","null","-"],check=True)
def words(s):
    s=unicodedata.normalize("NFC",s).casefold()
    for a,b in [("bốn trăm","400"),("năm trăm","500"),("sáu trăm","600"),("một trăm hai mươi","120"),("một trăm năm mươi","150"),("một trăm","100"),("năm mươi","50"),("năm","5"),("robots","robot")]:
      s=re.sub(r"\b"+a+r"\b",b,s)
    return re.findall(r"\w+",s)
out=Path("final-audio-report");out.mkdir(exist_ok=True)
model=WhisperModel(m["model"],device="cpu",compute_type="int8",cpu_threads=4)
report={"video_sha256":m["video_sha256"],"audio_sha256":m["audio_sha256"],"decoded_pcm_sha256":pcm_hash,"model":m["model"],"human_audition":False,"approved_for_publication":False,"status":"ASR_MEASUREMENT_ONLY","cues":[]}
with tempfile.TemporaryDirectory() as d:
 for i,c in enumerate(m["cues"],1):
    w=Path(d)/f"{i}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(c["start"]),"-i",str(p),"-t",str(c["end"]-c["start"]),"-ar","16000","-ac","1",str(w)],check=True)
    decoded=subprocess.check_output(["ffmpeg","-v","error","-i",str(w),"-ar","16000","-ac","1","-f","f32le","-"])
    wave=np.frombuffer(decoded,dtype="<f4").copy()
    assert wave.size>0 and np.isfinite(wave).all(),"ASR_ARRAY_INVALID"
    seg,_=model.transcribe(wave,language="vi",beam_size=5,condition_on_previous_text=False,vad_filter=False)
    heard=" ".join(s.text.strip() for s in seg)
    r={**c,"cue":i,"recognized":heard,"similarity":round(SequenceMatcher(None,words(c["expected"]),words(heard),autojunk=False).ratio(),4)}
    report["cues"].append(r);print("FINAL_CUE_ASR",json.dumps(r,ensure_ascii=False),flush=True)
    (out/(item+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("FINAL_AUDIO_CHECKPOINT",json.dumps({"id":item,"video_sha256":m["video_sha256"],"pcm_sha256":pcm_hash,"measured_cues":len(report["cues"]),"approved":False}),flush=True)
