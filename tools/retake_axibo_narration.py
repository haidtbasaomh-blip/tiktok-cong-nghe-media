"""Retake only the AXIBO V3 cues flagged by independent recognition."""

import hashlib
import json
import shutil
import tempfile
import wave
from difflib import SequenceMatcher
from pathlib import Path

from render_axibo_narration import LINES, PRESET, RATE, fit_narration
from verify_axibo_narration import decode_for_asr, tokens

TARGET_CUES = (3, 6, 7)
TEMPERATURES = (0.35, 0.52, 0.76)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(model, wav, line):
    segs, _ = model.transcribe(decode_for_asr(wav), language="vi", beam_size=5,
                               condition_on_previous_text=False)
    heard = " ".join(s.text.strip() for s in segs).strip()
    score = SequenceMatcher(None, tokens(line), tokens(heard), autojunk=False).ratio()
    return {"transcript": heard, "score": round(score, 4)}


def main():
    from faster_whisper import WhisperModel
    from vieneu import Vieneu

    v3 = Path("baseline")
    folder = v3 / "axibo-voice"
    proof = json.loads((folder / "voice-proof.json").read_text(encoding="utf-8"))
    assert len(proof["segments"]) == len(LINES)
    assert proof["preset"] == PRESET and not proof["approval"]
    originals = [entry.copy() for entry in proof["segments"]]
    out = Path("axibo-retake")
    out.mkdir()
    tts = Vieneu(precision="int8")
    assert tts.sample_rate == RATE
    recognizer = WhisperModel("Systran/faster-whisper-small", device="cpu", compute_type="int8", cpu_threads=4)
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i, (line, old) in enumerate(zip(LINES, proof["segments"]), 1):
            name = f"{i:02d}.wav"
            path = folder / name
            assert old["scene"] == i and old["sha256"] == digest(path)
            assert old["sha256_script"] == hashlib.sha256(line.encode()).hexdigest()
            output = out / name
            shutil.copyfile(path, output)
            if i not in TARGET_CUES:
                continue
            baseline = check(recognizer, path, line)
            best = baseline
            choices = []
            for t in TEMPERATURES:
                try:
                    pcm, tempo = fit_narration(tts.infer(line, voice=PRESET, temperature=t))
                except ValueError as e:
                    choices.append({"temperature": t, "held": str(e)})
                    continue
                p = tmp / name
                with wave.open(str(p), "wb") as w:
                    w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    w.writeframes(pcm.tobytes())
                scored = {**check(recognizer, p, line), "temperature": t}
                choices.append(scored)
                if scored["score"] > best["score"]:
                    best = scored
                    shutil.copyfile(p, output)
                    old.update(sha256=digest(p), seconds=round(len(pcm) / RATE, 3), tempo=round(tempo, 3))
            checks.append({"scene": i, "baseline": baseline, "selected": best,
                           "attempts": choices, "wav_sha256": digest(output)})
            print("RETAKE", json.dumps(checks[-1], ensure_ascii=False), flush=True)
    proof["approval"] = False
    proof["human_audition"] = False
    del recognizer, tts
    validation = WhisperModel("Systran/faster-whisper-medium", device="cpu", compute_type="int8", cpu_threads=4)
    for item in checks:
        i = item["scene"]
        name = f"{i:02d}.wav"
        item["second_check_before"] = check(validation, folder / name, LINES[i - 1])
        item["second_check_after"] = check(validation, out / name, LINES[i - 1])
        if item["second_check_after"]["score"] < item["second_check_before"]["score"]:
            shutil.copyfile(folder / name, out / name)
            proof["segments"][i - 1] = originals[i - 1]
            item["rolled_back"] = True
        item["final_sha256"] = digest(out / name)
        print("VALIDATION", json.dumps(item, ensure_ascii=False), flush=True)
    (out / "voice-proof.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "retake-qa.json").write_text(json.dumps({"approval": False, "scenes": checks},
                                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
