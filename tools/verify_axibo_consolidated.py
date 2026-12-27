"""Verify final AXIBO narration against unchanged V3 captions."""

import hashlib
import json
import shutil
from difflib import SequenceMatcher
from pathlib import Path

from render_axibo_narration import LINES, PRESET
from verify_axibo_narration import decode_for_asr, tokens


def read_voice(folder, i, line):
    proof = json.loads((folder / "voice-proof.json").read_text(encoding="utf-8"))
    entry = proof["segments"][i - 1]
    path = folder / f"{i:02d}.wav"
    assert proof["preset"] == PRESET and not proof["approval"]
    assert entry["scene"] == i
    assert entry["sha256_script"] == hashlib.sha256(line.encode()).hexdigest()
    assert entry["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    return proof, entry, path


def main():
    from faster_whisper import WhisperModel

    out = Path("axibo-consolidated")
    out.mkdir()
    proof = None
    entries = []
    sources = []
    for i, line in enumerate(LINES, 1):
        if i == 2:
            folder, run = Path("name-reference"), 52060362586
        else:
            folder, run = Path("retake"), 52066613979
        source, entry, path = read_voice(folder, i, line)
        if proof is None:
            proof = source
        assert all(source[k] == proof[k] for k in ("provider", "preset", "sdk", "license_evidence"))
        shutil.copyfile(path, out / path.name)
        entries.append(entry)
        sources.append(run)
    proof["segments"] = entries
    (out / "voice-proof.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    model = WhisperModel("Systran/faster-whisper-medium", device="cpu", compute_type="int8", cpu_threads=4)
    checks = []
    for i, line in enumerate(LINES, 1):
        audio = decode_for_asr(out / f"{i:02d}.wav")
        parts, _ = model.transcribe(audio, language="vi", beam_size=5, condition_on_previous_text=False)
        transcript = " ".join(p.text.strip() for p in parts).strip()
        score = SequenceMatcher(None, tokens(line), tokens(transcript), autojunk=False).ratio()
        item = {"scene": i, "source_run": sources[i - 1], "sha256": entries[i - 1]["sha256"],
                "expected": line, "transcript": transcript, "raw_similarity": round(score, 4)}
        checks.append(item)
        print("FINAL_ASR", json.dumps(item, ensure_ascii=False), flush=True)
    result = {"model": "Systran/faster-whisper-medium", "approved_for_buffer": False,
              "human_audition": False, "scenes": checks}
    (out / "final-asr.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
