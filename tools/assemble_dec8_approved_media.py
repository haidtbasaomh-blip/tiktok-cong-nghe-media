#!/usr/bin/env python3
"""Reconstruct the two owner-approved MP4s from immutable Git blob parts."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

PARTS = Path("publication/dec8-approved-parts")
DESTINATION = Path("publication/approved-dec8")
PART_SIZE = 54000
APPROVAL = "owner-approved-december-8-exact-two-revisions"
FILES = {
    "startup": {"parts": 32, "bytes": 1687777,
                "sha256": "a50a8b1182197bdbfc15c6c402d7a61301eb121972ce59c1dac497f4d9d26172"},
    "snip": {"parts": 33, "bytes": 1775770,
             "sha256": "459bdfa2bb36025394316ff70808db47384ae23d2603aba2b42ee6d96f3b9946"},
}

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_mp4(path):
    command = ["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate",
               "-of", "json", str(path)]
    metadata = json.loads(subprocess.check_output(command))
    video, audio = metadata["streams"]
    if video != {"codec_type": "video", "codec_name": "h264", "width": 720, "height": 1280,
                 "avg_frame_rate": "30/1"}:
        raise ValueError(f"Unexpected MP4 video track: {path.name}")
    if audio.get("codec_type") != "audio" or audio.get("codec_name") != "aac":
        raise ValueError(f"Unexpected MP4 audio track: {path.name}")
    if abs(float(metadata["format"]["duration"]) - 58) > .03:
        raise ValueError(f"Unexpected MP4 duration: {path.name}")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(path),
                    "-f", "null", "-"], check=True)

def assemble(item, output, evidence):
    folder = PARTS / item
    names = [f"{i:03d}.part" for i in range(evidence["parts"])]
    if sorted(entry.name for entry in folder.iterdir()) != names:
        raise ValueError(f"Missing, duplicated or unexpected part names for {item}")
    with output.open("wb") as target:
        for i, name in enumerate(names):
            part = folder / name
            if part.is_symlink() or not part.is_file():
                raise ValueError(f"Part is not an ordinary file: {part}")
            expected = min(PART_SIZE, evidence["bytes"] - i * PART_SIZE)
            if part.stat().st_size != expected:
                raise ValueError(f"Wrong part length for {item}/{name}")
            target.write(part.read_bytes())
    if output.stat().st_size != evidence["bytes"] or sha256(output) != evidence["sha256"]:
        raise ValueError(f"Reconstructed file did not match approved length and SHA-256: {item}")
    verify_mp4(output)

def main():
    manifest = json.loads((PARTS / "ready.json").read_text(encoding="utf-8"))
    if manifest != {"approval": APPROVAL, "files": FILES}:
        raise ValueError("Ready manifest did not match the exact two approved MP4s")
    DESTINATION.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DESTINATION) as directory:
        temporary = Path(directory)
        for name, evidence in FILES.items():
            target = DESTINATION / f"{name}.mp4"
            if target.exists() and sha256(target) != evidence["sha256"]:
                raise ValueError(f"Refusing to overwrite an existing different MP4: {target}")
            assemble(name, temporary / target.name, evidence)
        for name, evidence in FILES.items():
            target = DESTINATION / f"{name}.mp4"
            if not target.exists():
                (temporary / target.name).replace(target)
            print(f"EXACT_MP4_VERIFIED {target} {evidence['bytes']} {evidence['sha256']}")

if __name__ == "__main__":
    main()
