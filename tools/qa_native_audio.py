"""Measure actual pinned MP4 speech with free CPU ASR; never approve or publish."""
import argparse,hashlib,json,re,unicodedata,subprocess,os
from pathlib import Path
from difflib import SequenceMatcher
EXPECTED={
"TIP101":"87496a4e4f45c018755dc3cd393200c02ee7d16e6d6e1a2b2d00457b1d1232a9",
"TIP102":"c0447ceb0f4871b38815afdbc18b424105d75a1ec5fdc74b7a70a6a4073940ab",
"TIP103":"7b12d83f5d1db89073acbb4b07a4ca74844ced702d9b9049010c10f1e79806b9"}
CAPTURE="61ea25da23d76456c89bcd7cf5f6f8d65d291ffbbd2224d08e5cccb9a324f558"

def normalize(s):
    return " ".join(re.sub(r"[^\w\s]"," ",unicodedata.normalize("NFKC",s).casefold()).split())

def word_error_rate(reference,hypothesis):
    a=normalize(reference).split();b=normalize(hypothesis).split();row=list(range(len(b)+1))
    for i,wa in enumerate(a,1):
        nxt=[i]
        for j,wb in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(wa!=wb)))
        row=nxt
    return row[-1]/max(1,len(a))

def pinned_inputs(root):
    inputs=[]
    for vid,digest in EXPECTED.items():
        p=root/(vid+"_ANHKHOI_DO.mp4")
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise RuntimeError("EXACT_MP4_SHA_MISMATCH:"+vid)
        proof=json.loads((root/(vid+".json")).read_text(encoding="utf8"))
        if proof.get("sha256")!=digest or proof.get("source_capture_sha256")!=CAPTURE:
            raise RuntimeError("EXACT_MP4_PROVENANCE_MISMATCH:"+vid)
        if any(proof.get(k) is not False for k in ("approved_for_publication","approved_for_buffer","agent_audio_visual_qa")):
            raise RuntimeError("REVIEW_APPROVAL_STATE_CHANGED:"+vid)
        if len(proof["pacing"])!=7 or proof["duration_seconds"]!=58:
            raise RuntimeError("EXACT_NARRATION_SCENES_INVALID:"+vid)
        inputs.append((vid,p,proof))
    return inputs

def decode_pinned_pcm(path):
    import numpy as np
    raw=subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(path),"-vn","-f","f32le","-ac","1","-ar","16000","pipe:1"])
    samples=np.frombuffer(raw,dtype="<f4").copy()
    if not len(samples) or not np.isfinite(samples).all() or abs(len(samples)/16000-58)>.1 or float(np.max(np.abs(samples)))<.01:
        raise RuntimeError("EXACT_AUDIO_PCM_INVALID")
    print("ACTUAL_PCM_DECODE_PASS",path.name,len(samples),flush=True)
    return samples

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--media",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);ap.add_argument("--check-only",action="store_true");args=ap.parse_args()
    inputs=pinned_inputs(args.media)
    print("EXACT_NATIVE_MP4_INPUTS_PASS",len(inputs),flush=True)
    if args.check_only:return
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    os.environ["ORT_DISABLE_TELEMETRY"]="1"
    from huggingface_hub import snapshot_download
    model_path=snapshot_download("Systran/faster-whisper-medium",cache_dir="/tmp/native-asr-model")
    os.environ["HF_HUB_OFFLINE"]="1"
    from faster_whisper import WhisperModel
    model=WhisperModel(model_path,device="cpu",compute_type="int8",cpu_threads=2,num_workers=1,local_files_only=True)
    args.out.mkdir(parents=True,exist_ok=True)
    summary=[]
    for vid,p,proof in inputs:
        samples=decode_pinned_pcm(p)
        segments,info=model.transcribe(samples,language="vi",beam_size=5,temperature=0,vad_filter=False,condition_on_previous_text=False,word_timestamps=True)
        segments=list(segments)
        records=[{"start":s.start,"end":s.end,"text":s.text,"avg_logprob":s.avg_logprob,"no_speech_prob":s.no_speech_prob,
                  "words":[{"start":w.start,"end":w.end,"word":w.word,"probability":w.probability} for w in (s.words or [])]} for s in segments]
        recognized=" ".join(s.text.strip() for s in segments)
        expected=" ".join(x["text"] for x in proof["pacing"])
        score=SequenceMatcher(None,normalize(expected),normalize(recognized),autojunk=False).ratio()
        out={"id":vid,"sha256":proof["sha256"],"source_run":49793516343,"source_artifact":16997895965,
             "method":"faster-whisper1.2.1 medium CPU int8; vi; beam5; no initial prompt; no expected-script conditioning",
             "recognized_text":recognized,"expected_narration":expected,"normalized_character_similarity":round(score,6),
             "normalized_word_sequence_similarity":round(SequenceMatcher(None,normalize(expected).split(),normalize(recognized).split(),autojunk=False).ratio(),6),
             "word_error_rate":round(word_error_rate(expected,recognized),6),"segments":records,
             "duration":info.duration,"decoder":"FFmpeg actual AAC to16000Hzmono PCM float32; no resynthesis","decoded_samples":len(samples),"model":"Systran/faster-whisper-medium","model_revision":Path(model_path).name,"telemetry_disabled_before_import":True,"hf_offline_during_inference":True,"status":"ASR_MEASURED_REQUIRES_REVIEW",
             "human_audition":False,"approved_for_publication":False,"approved_for_buffer":False,
             "limitations":"ASR text/errors are evidence for review, not proof of pronunciation quality or human listening; no invented pass threshold."}
        (args.out/(vid+"-asr.json")).write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        summary.append({k:out[k] for k in ("id","sha256","normalized_character_similarity","word_error_rate","recognized_text","status","approved_for_buffer")})
        print("NATIVE_AUDIO_ASR_MEASURED",json.dumps(summary[-1],ensure_ascii=False),flush=True)
    (args.out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":main()
