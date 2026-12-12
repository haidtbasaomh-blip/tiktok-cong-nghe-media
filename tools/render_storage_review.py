"""Render original Storage diagrams with a pinned 58-second voice mix."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


STEM = "WIN11_05_STORAGE_TEMPORARY_FILES"
SOURCE_COMMIT = "9f1c33c68efeff2fc4e496c794534ae6f1170986"
SOURCE_SHA = "4f114d2e101aafb887025c1932521fe089d3b9de820c6f083d54a1b919969b62"
SRT_BLOB = "1431e40e38523c90c93c0f9e51f1eb05cdd0037d"
BOUNDARIES = (0, 7, 18, 31, 46, 58)
SCENES = (
    ("Ổ C sắp đầy?", ("Xem dung lượng trước", "Tìm nhóm chiếm chỗ", "Quyết định sau")),
    ("Mở mục lưu trữ", ("Settings", "System", "Storage")),
    ("Kiểm tra tệp tạm", ("Xem từng nhóm", "Mở Temporary files", "Đọc dung lượng")),
    ("Xem lại từng mục", ("Downloads • kiểm tra", "Thùng rác • kiểm tra", "Đọc tổng đã chọn")),
    ("Giữ dữ liệu cần thiết", ("Còn phân vân? Dừng lại", "Máy cơ quan • theo quy định", "Chưa bật tự dọn")),
)
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(size, bold=False):
    suffix = "-Bold" if bold else ""
    return ImageFont.truetype(str(FONT_DIR / f"DejaVuSans{suffix}.ttf"), size)


def run(*args):
    return subprocess.check_output(list(map(str, args)))


def ffmpeg(*args):
    return run("ffmpeg", "-nostdin", "-v", "error", "-xerror", *args)


def audio_hash(path):
    return ffmpeg("-i", path, "-map", "0:a:0", "-c:a", "copy", "-f", "hash",
                  "-hash", "sha256", "-").decode().strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cues(srt):
    cues = []
    for index, block in enumerate(re.split(r"\n\s*\n", srt.strip())):
        number, timing, *lines = block.splitlines()
        if index >= len(SCENES) or number != str(index + 1) or not lines:
            raise ValueError("Invalid subtitle sequence")
        expected = " --> ".join(f"00:00:{t:02},000" for t in BOUNDARIES[index:index + 2])
        if timing != expected:
            raise ValueError("Unexpected original subtitle timing")
        cues.append(" ".join(lines))
    if len(cues) != len(SCENES):
        raise ValueError("All five subtitle cues are required")
    return cues


def wrap(draw, message, text_font, width):
    result = []
    line = ""
    for word in message.split():
        candidate = (line + " " + word).strip()
        if line and draw.textlength(candidate, font=text_font) > width:
            result.append(line)
            line = word
        else:
            line = candidate
    if line:
        result.append(line)
    if any(draw.textlength(line, font=text_font) > width for line in result):
        raise ValueError("Text exceeds review width")
    return result


def scene(index, caption, path, scenes, caption_top):
    title, items = scenes[index]
    bg, light, teal, ink = "#111b2a", "#ecf5f6", "#64d9c0", "#132333"
    im = Image.new("RGB", (720, 1280), bg)
    d = ImageDraw.Draw(im)
    d.ellipse((490, -310, 1010, 240), fill="#193644")
    d.text((60, 116), "GÓC CÔNG NGHỆ TIỆN ÍCH", font=font(21, True), fill=teal)
    d.text((60, 159), "SƠ ĐỒ MINH HỌA  •  WINDOWS 11", font=font(19), fill=light)
    d.text((60, 222), title, font=font(39, True), fill=light)
    for i, item in enumerate(items):
        y = 315 + i * 112
        d.rounded_rectangle((60, y, 610, y + 88), radius=18, fill=light)
        d.ellipse((76, y + 19, 126, y + 69), fill=teal)
        d.text((101, y + 44), str(i + 1), anchor="mm", font=font(23, True), fill=ink)
        item_font = font(24, True)
        if d.textlength(item, font=item_font) > 445:
            raise ValueError("Step text exceeds card width")
        d.text((144, y + 44), item, anchor="lm", font=item_font, fill=ink)
    step = 550 // len(scenes)
    for i in range(len(scenes)):
        x = 60 + i * step
        d.rounded_rectangle((x, 676, x + step - 14, 684), radius=4, fill=teal if i <= index else "#36505e")
    subtitle_font = font(26)
    lines = wrap(d, caption, subtitle_font, 496)
    if len(lines) > 5:
        raise ValueError("Caption exceeds the layout")
    d.rounded_rectangle((60, caption_top, 610, caption_top + 55 + 39 * len(lines)), radius=18, fill="#233746")
    for i, line in enumerate(lines):
        d.text((82, caption_top + 24 + 39 * i), line, font=subtitle_font, fill=light)
    im.save(path)


def render(source, cues, output, *, stem=STEM, boundaries=BOUNDARIES, scenes=SCENES, caption_top=730):
    output.mkdir(parents=True, exist_ok=True)
    video = (output / f"{stem}_58_GIAY_SO_DO_CHO_DUYET.mp4").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        chunks = []
        for i, cue in enumerate(cues):
            image = output / f"scene-{i + 1:02}.png"
            scene(i, cue, image, scenes, caption_top)
            clip = Path(tmp) / f"scene-{i + 1:02}.mp4"
            frames = round((boundaries[i + 1] - boundaries[i]) * 30)
            ffmpeg("-loop", 1, "-framerate", 30, "-i", image, "-frames:v", frames,
                   "-an", "-c:v", "libx264", "-preset", "fast", "-crf", 19,
                   "-threads", 2, "-pix_fmt", "yuv420p", clip)
            chunks.append(f"file '{clip.name}'\n")
        manifest = Path(tmp) / "scenes.txt"
        manifest.write_text("".join(chunks), encoding="utf8")
        ffmpeg("-f", "concat", "-safe", 1, "-i", manifest, "-i", source,
               "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart", video)
    ffmpeg("-i", video, "-f", "null", "-")
    info = json.loads(run("ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames:format=duration",
                          "-of", "json", video))
    streams = info["streams"]
    v = streams[0]
    if (v["codec_type"], v["codec_name"], v["width"], v["height"],
        v["avg_frame_rate"], v["nb_frames"]) != ("video", "h264", 720, 1280, "30/1", "1740"):
        raise ValueError("Unexpected review video format")
    if len(streams) != 2 or streams[1]["codec_name"] != "aac" or abs(float(info["format"]["duration"]) - 58) > 0.05:
        raise ValueError("Unexpected audio or duration")
    original_audio = audio_hash(source)
    if original_audio != audio_hash(video):
        raise ValueError("Voice mix changed")
    return video, original_audio, info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.source / f"{STEM}_58_GIAY_GIONG_ANH_KHOI_CHO_DUYET.mp4"
    srt = args.source / f"{STEM}.srt"
    if sha(source) != SOURCE_SHA:
        raise ValueError("Source MP4 SHA-256 mismatch")
    data = srt.read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != SRT_BLOB:
        raise ValueError("Original subtitle blob mismatch")
    video, audio, info = render(source, load_cues(data.decode("utf8")), args.output)
    shutil.copyfile(srt, args.output / srt.name)
    proof = {
        "id": STEM,
        "status": "review_only",
        "approvedForPublication": False,
        "approvedForBuffer": False,
        "sourceCommit": SOURCE_COMMIT,
        "sourceSha256": SOURCE_SHA,
        "subtitleSha256": sha(srt),
        "sha256": sha(video),
        "audioPacketHashUnchanged": audio,
        "framesDecoded": 1740,
        "scenes": len(SCENES),
        "captionsBurnedIn": True,
        "visualSource": "original self-drawn diagrams; no Windows screenshots",
        "sourceReference": "https://support.microsoft.com/en-us/windows/experience/storage-filemanagement/storage-settings-in-windows",
        "remainingReview": ["phone listening", "TikTok overlay safe area", "owner approval for final SHA"],
        "ffprobe": info,
    }
    payload = json.dumps(proof, ensure_ascii=False, indent=2)
    (args.output / "proof.json").write_text(payload + "\n", encoding="utf8")
    print(payload)


if __name__ == "__main__":
    main()
