"""Render and independently transcribe one replacement narration cue."""

import hashlib
import json
import wave
from difflib import SequenceMatcher
from pathlib import Path

from render_axibo_narration import PRESET, RATE, fit_narration
from verify_axibo_narration import decode_for_asr, tokens

LINE = "Đội kỹ sư tại Canada giới thiệu dự án robot hình người."


def main():
    from faster_whisper import WhisperModel
    from vieneu import Vieneu

    engine = Vieneu(precision="int8")
    assert engine.sample_rate == RATE
    model = WhisperModel("Systran/faster-whisper-medium", device="cpu", compute_type="int8", cpu_threads=4)
    out = Path("axibo-v4-cue")
    out.mkdir()
    trials = []
    for i, t in enumerate((0.35, 0.52, 0.76), 1):
        samples, tempo = fit_narration(engine.infer(LINE, voice=PRESET, temperature=t))
        p = out / f"trial-{i}.wav"
        with wave.open(str(p), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            w.writeframes(samples.tobytes())
        parts, _ = model.transcribe(decode_for_asr(p), language="vi", beam_size=5,
                                    condition_on_previous_text=False)
        transcript = " ".join(s.text.strip() for s in parts).strip()
        item = {"trial": i, "temperature": t, "tempo": round(tempo, 3),
                "seconds": round(len(samples) / RATE, 3), "transcript": transcript,
                "similarity": round(SequenceMatcher(None, tokens(LINE), tokens(transcript), autojunk=False).ratio(), 4),
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        trials.append(item)
        print("CUE_TRIAL", json.dumps(item, ensure_ascii=False), flush=True)
        if item["similarity"] == 1.0:
            break
    best = max(trials, key=lambda t: t["similarity"])
    (out / f"trial-{best['trial']}.wav").replace(out / "02.wav")
    evidence = {"scene": 2, "preset": PRESET, "line": LINE, "model": "Systran/faster-whisper-medium",
                "selected": best, "sha256_script": hashlib.sha256(LINE.encode()).hexdigest(),
                "trials": trials, "approved_for_buffer": False}
    (out / "cue-review.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("CUE_SELECTED", json.dumps(evidence, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
