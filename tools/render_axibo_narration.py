"""Render eight WAV files for the AXIBO Junior picture master. QA use only."""

import hashlib
import json
import subprocess
import wave
from importlib.metadata import version
from pathlib import Path

import numpy as np

RATE = 48000
WINDOW = int(6.70 * RATE)
PRESET = "Anh Khôi"
LICENSE = "https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq"
LINES = (
    "Vì sao một đội ở Canada làm năm mẫu robot trên cùng một nền tảng?",
    "Ngày 22 tháng 12, AXIBO công bố dự án robot hình người của đội tại Waterloo.",
    "Hãng cho biết họ dùng chung nền tảng để thử nhiều kiểu robot.",
    "Cách làm đó cho phép đội phát triển tái sử dụng một phần thiết kế giữa các mẫu.",
    "Mẫu được hãng giới thiệu trước là Junior. AXIBO mô tả máy có lớp vỏ ngoài mềm.",
    "Thiết kế mô-đun của Junior hướng tới việc sửa chữa dễ hơn.",
    "AXIBO dự kiến đưa Junior đến các phòng lab, nhóm chế tạo và dây chuyền của hãng năm 2027.",
    "Đó là kế hoạch AXIBO công bố. Mốc triển khai vẫn cần theo dõi.",
)


def fit_narration(data):
    data = np.asarray(data, dtype="<f4").reshape(-1)
    if not np.isfinite(data).all():
        raise ValueError("Nonfinite narration")
    active = np.flatnonzero(np.abs(data) > 0.004)
    if len(active) < RATE // 4:
        raise ValueError("Inaudible narration")
    data = data[max(0, int(active[0]) - 1920):int(active[-1]) + 3841]
    tempo = max(1.0, len(data) / WINDOW * 1.025)
    if tempo > 1.28:
        raise ValueError(f"Narration requires {tempo:.2f}x speech tempo")
    if len(data) > WINDOW:
        adjusted = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
             "-i", "-", "-af", f"atempo={tempo:.6f}", "-f", "f32le", "-"],
            input=data.tobytes(), capture_output=True, check=True, timeout=30,
        )
        data = np.frombuffer(adjusted.stdout, dtype="<f4")
    if len(data) > WINDOW:
        raise ValueError("Narration exceeds the picture cue")
    level = min(0.12 / np.sqrt(np.mean(data * data)), 0.76 / np.max(np.abs(data)))
    pcm = np.rint(data * level * 32767).astype("<i2")
    if np.count_nonzero(np.abs(pcm) > 250) < RATE // 5:
        raise ValueError("Normalized narration is inaudible")
    return pcm, tempo


def main():
    from vieneu import Vieneu

    sdk = version("vieneu")
    if sdk != "3.7.1":
        raise RuntimeError(f"Unexpected SDK {sdk}")
    model = Vieneu(precision="int8")
    if model.sample_rate != RATE:
        raise RuntimeError(f"Unexpected model sample rate {model.sample_rate}")
    out = Path("axibo-voice")
    out.mkdir()
    entries = []
    for index, line in enumerate(LINES, 1):
        try:
            pcm, tempo = fit_narration(model.infer(line, voice=PRESET, temperature=0.65))
        except ValueError as exc:
            raise ValueError(f"Scene {index}: {exc}") from exc
        p = out / f"{index:02d}.wav"
        with wave.open(str(p), "wb") as writer:
            writer.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            writer.writeframes(pcm.tobytes())
        item = {
            "scene": index,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "sha256_script": hashlib.sha256(line.encode("utf-8")).hexdigest(),
            "seconds": round(len(pcm) / RATE, 3),
            "tempo": round(tempo, 3),
        }
        entries.append(item)
        print(f"Scene {index}: {item['seconds']:.3f}s, tempo {tempo:.3f}", flush=True)
    proof = {
        "provider": "VieNeu-TTS-v3-Turbo",
        "preset": PRESET,
        "license_evidence": LICENSE,
        "sdk": sdk,
        "approval": False,
        "asr_verified": False,
        "human_audition": False,
        "segments": entries,
    }
    (out / "voice-proof.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
