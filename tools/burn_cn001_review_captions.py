"""Produce a captioned CN001 review file from the pinned narration artifact."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import sys

SOURCE_SHA = "16f075631a2e70d0a8c14cefe3f914d26c28bfff7ccec4ac5bcf820720d34359"
TIMECODE = re.compile(r"(\d\d):(\d\d):(\d\d),(\d{3})")


def milliseconds(value):
    groups = TIMECODE.fullmatch(value).groups()
    hours, minutes, seconds, fraction = map(int, groups)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction


def ass_time(ms):
    ticks = ms // 10
    seconds, fraction = divmod(ticks, 100)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}.{fraction:02}"


def make_ass(srt):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Review,DejaVu Sans,28,&H00FFFFFF,&H00FFFFFF,&H00101725,&H00101725,-1,0,0,0,100,100,0,0,3,5,0,2,96,96,310,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    previous = 0
    events = []
    for index, block in enumerate(re.split(r"\n\s*\n", srt.strip()), 1):
        seq, times, *lines = block.splitlines()
        if seq != str(index) or not 1 <= len(lines) <= 2:
            raise ValueError("Unexpected cue sequence or line count")
        start, end = map(milliseconds, times.split(" --> "))
        if not previous <= start < end <= 58000 or start // 10 == end // 10:
            raise ValueError("Invalid cue timing")
        if any(not line or len(line) > 38 or any(c in line for c in "{}\\") for line in lines):
            raise ValueError("Unexpected cue text")
        previous = end
        events.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Review,,0,0,0,,"
            + r"\N".join(lines)
        )
    return header + "\n".join(events) + "\n", len(events)


def ffmpeg(*args, cwd=None):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                                    *map(str, args)], cwd=cwd)


def audio_hash(path):
    return ffmpeg("-i", path, "-map", "0:a:0", "-c:a", "copy", "-f", "hash",
                  "-hash", "sha256", "-").decode().strip()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(source_dir, output_dir):
    source = (source_dir / "CN001_58_GIAY_CHO_DUYET.mp4").resolve()
    proof = json.loads((source_dir / "CN001_proof.json").read_text(encoding="utf-8"))
    if file_hash(source) != SOURCE_SHA or proof.get("sha256") != SOURCE_SHA:
        raise ValueError("Unexpected CN001 source")
    if proof.get("voice_preset") != "Anh Khôi" or proof.get("status") != "review_only":
        raise ValueError("Expected the narrated review source")
    captions = source_dir / "CN001.srt"
    ass, cues = make_ass(captions.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    video = (output_dir / "CN001_58_GIAY_PHU_DE_CHO_DUYET.mp4").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "captions.ass").write_text(ass, encoding="utf-8")
        ffmpeg("-i", source, "-map", "0:v:0", "-map", "0:a:0",
               "-vf", "scale=576:1024,pad=720:1280:72:0:0x101527,ass=captions.ass",
               "-c:v", "libx264", "-preset", "fast", "-crf", 19, "-threads", 2,
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", video, cwd=tmp)
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", video,
    ]))
    stream = info["streams"][0]
    if (stream.get("width"), stream.get("height"), stream.get("avg_frame_rate")) != (720, 1280, "30/1"):
        raise ValueError("Unexpected review video format")
    if abs(float(info["format"]["duration"]) - 58) > .05 or audio_hash(source) != audio_hash(video):
        raise ValueError("Duration or AAC packets changed")
    ffmpeg("-i", video, "-f", "null", "-")
    shutil.copyfile(captions, output_dir / "CN001.srt")
    for second in (2, 9, 20, 29, 38, 47, 55):
        ffmpeg("-ss", second, "-i", video, "-frames:v", 1, "-threads", 1,
               output_dir / f"review-{second:02}.png")
    report = {**proof, "source_sha256": SOURCE_SHA, "sha256": file_hash(video),
              "subtitle_sha256": file_hash(captions), "burned_in_cues": cues,
              "aac_packets_preserved": True, "ffprobe": info, "status": "review_only",
              "publish_ready": False}
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    (output_dir / "CN001_proof.json").write_text(payload, encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
