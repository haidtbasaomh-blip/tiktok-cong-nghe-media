"""Transcribe each render segment independently and retain exact input hashes."""

import hashlib
import json
import re
import subprocess
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

from render_axibo_narration import LINES


def tokens(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold())


def decode_for_asr(path):
    pcm = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
         "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        timeout=30,
    )
    return np.frombuffer(pcm, dtype="<f4")


def main():
    from faster_whisper import WhisperModel

    folder = Path("axibo-voice")
    proof = json.loads((folder / "voice-proof.json").read_text(encoding="utf-8"))
    if len(proof["segments"]) != len(LINES):
        raise ValueError("Incomplete voice manifest")
    model = WhisperModel("Systran/faster-whisper-small", device="cpu", compute_type="int8", cpu_threads=4)
    checks = []
    for index, (entry, expected) in enumerate(zip(proof["segments"], LINES), 1):
        path = folder / f"{index:02d}.wav"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if (entry["scene"] != index or entry["sha256"] != digest
                or entry["sha256_script"] != hashlib.sha256(expected.encode()).hexdigest()):
            raise ValueError(f"Voice manifest does not match scene {index}")
        segments, _ = model.transcribe(decode_for_asr(path), language="vi", beam_size=5,
                                       condition_on_previous_text=False)
        heard = " ".join(s.text.strip() for s in segments).strip()
        ratio = SequenceMatcher(None, tokens(expected), tokens(heard), autojunk=False).ratio()
        item = {"scene": index, "wav_sha256": digest, "expected": expected,
                "asr_transcript": heard, "word_sequence_similarity": round(ratio, 4)}
        checks.append(item)
        print("AXIBO_ASR_SCENE", json.dumps(item, ensure_ascii=False), flush=True)
    result = {"voice_run": 52060362586, "model": "Systran/faster-whisper-small",
              "language": "vi", "human_audition": False, "approved_for_buffer": False,
              "scenes": checks}
    Path("axibo-asr.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")


if __name__ == "__main__":
    main()
