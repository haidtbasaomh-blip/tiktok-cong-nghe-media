"""Independent actual LF002 speech measurement; exact SHA, no approval/publication."""
import argparse,hashlib,json,re,unicodedata,subprocess,os
from pathlib import Path
from difflib import SequenceMatcher
SHA="b60b827b843d395419199f93d97a12c761baf5b92941f5e6b0b7484a07ae936f"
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


def decode_pinned_pcm(path):
    import numpy as np
    raw=subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(path),"-vn","-f","f32le","-ac","1","-ar","16000","pipe:1"])
    samples=np.frombuffer(raw,dtype="<f4").copy()
    if not len(samples) or not np.isfinite(samples).all() or abs(len(samples)/16000-22)>.1 or float(np.max(np.abs(samples)))<.01:
        raise RuntimeError("EXACT_AUDIO_PCM_INVALID")
    print("ACTUAL_PCM_DECODE_PASS",path.name,len(samples),flush=True)
    return samples


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--check-only",action="store_true");args=ap.parse_args()
    root=Path("review/LIFE-SHORT-20261217-LF002");p=root/"LF002.mp4"
    proof=json.loads((root/"LF002.json").read_text(encoding="utf8"))
    if hashlib.sha256(p.read_bytes()).hexdigest()!=SHA or proof.get("sha256")!=SHA or proof.get("id")!="LF002":
        raise RuntimeError("EXACT_LF002_SHA_OR_ID_MISMATCH")
    if any(proof.get(k) is not False for k in ("approved_for_publication","approved_for_buffer")):
        raise RuntimeError("LF002_APPROVAL_STATE_CHANGED")
    if not proof["original_script"] or not proof["original_vector_art"] or proof["third_party_audio_or_video"]:
        raise RuntimeError("LF002_PROVENANCE_INVALID")
    print("LF002_EXACT_INPUT_PASS",SHA,flush=True)
    if args.check_only:return
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1";os.environ["ORT_DISABLE_TELEMETRY"]="1"
    from huggingface_hub import snapshot_download
    model_path=snapshot_download("Systran/faster-whisper-medium",cache_dir="/tmp/lf002-asr-model")
    os.environ["HF_HUB_OFFLINE"]="1"
    from faster_whisper import WhisperModel
    model=WhisperModel(model_path,device="cpu",compute_type="int8",cpu_threads=2,num_workers=1,local_files_only=True)
    samples=decode_pinned_pcm(p)
    segments,info=model.transcribe(samples,language="vi",beam_size=5,temperature=0,vad_filter=False,condition_on_previous_text=False,word_timestamps=True)
    segments=list(segments);text=" ".join(s.text.strip() for s in segments)
    expected=" ".join(x["line"] for x in proof["pacing"])
    out={"id":"LF002","sha256":SHA,"source_commit":"53818225a1d47596dc6c1ba75ab03785c5605716",
         "source_run":49946561057,"source_artifact":17065529662,
         "recognized_text":text,"expected_narration":expected,
         "normalized_word_sequence_similarity":round(SequenceMatcher(None,normalize(expected).split(),normalize(text).split(),autojunk=False).ratio(),6),
         "word_error_rate":round(word_error_rate(expected,text),6),
         "segments":[{"start":s.start,"end":s.end,"text":s.text,"words":[{"start":w.start,"end":w.end,"word":w.word,"probability":w.probability} for w in s.words or []]} for s in segments],
         "model":"Systran/faster-whisper-medium","model_revision":Path(model_path).name,
         "method":"faster-whisper1.2.1 medium CPUint8 vi beam5; no initial prompt/no script conditioning",
         "duration":info.duration,"decoded_samples":len(samples),
         "status":"ASR_MEASURED_REQUIRES_REVIEW","human_audition":False,
         "approved_for_publication":False,"approved_for_buffer":False}
    folder=Path("lf002-asr");folder.mkdir(exist_ok=True)
    (folder/"asr.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LF002_ASR_MEASURED",json.dumps(out,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
