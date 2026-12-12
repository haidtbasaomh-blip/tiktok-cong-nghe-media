#!/usr/bin/env python3
"""Build an isolated CN001 review preview with original diagrams and licensed TTS."""
import argparse
import hashlib
import json
import subprocess
import tempfile
import textwrap
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, RATE, FPS = 720, 1280, 48000, 30
SAFE_X, SAFE_RIGHT = 52, 635
SOURCE = "https://support.microsoft.com/en-us/windows/experience/performance-optimization/tips-to-improve-pc-performance-in-windows"
VOICE_RIGHTS = "https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq"
SCENES = (
    (6, "Máy tính chậm?", "Xem chỉ số ngay lúc máy chậm.", "Chờ mãi mới mở được ứng dụng? Xem ba chỉ số ngay lúc máy chậm.", None),
    (8, "Mở Trình quản lý tác vụ", "Ctrl  +  Shift  +  Esc", "Trên Windows mười một, giữ phím Control, Shift và bấm Escape để mở Trình quản lý tác vụ.", None),
    (9, "CPU", "Đợi vài giây. Xem ứng dụng nào đứng đầu.", "Ở mục Tiến trình, bấm cột CPU để sắp xếp. Xem ứng dụng nào dùng CPU cao liên tục.", 0),
    (9, "RAM", "Đối chiếu khi mở nhiều ứng dụng.", "Bấm cột Bộ nhớ để xem ứng dụng nào chiếm RAM. Hãy lưu việc đang làm trước khi đóng chương trình.", 1),
    (9, "Ổ đĩa", "Theo dõi xem mức cao có kéo dài.", "Nếu cột Ổ đĩa thường xuyên cao, xem tiến trình nào đang hoạt động. Một lần lên cao khi mở ứng dụng là bình thường.", 2),
    (11, "Khởi động chậm?", "Chỉ tắt ứng dụng khởi động bạn biết rõ.", "Nếu máy chậm ngay sau khi đăng nhập, mở mục Ứng dụng khởi động. Chỉ tắt khởi động cùng máy cho ứng dụng bạn biết rõ và ít dùng.", None),
    (6, "Kiểm tra lại", "Ghi tên ứng dụng và chỉ số cao.", "Thử lại đúng việc lúc nãy. Nếu vẫn chậm, ghi tên ứng dụng và chỉ số cao để nhờ hỗ trợ.", None),
)

def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)

def font(size, bold=False):
    suffix = "-Bold" if bold else ""
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf", size)

def wrap(draw, text, face, width):
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if draw.textlength(candidate, font=face) > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = candidate
    assert all(draw.textlength(line, font=face) <= width for line in lines)
    return lines

def art(title, caption, highlight, index, count):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#101527")
    draw = ImageDraw.Draw(image)
    accent = "#69E9C8"
    draw.ellipse((378, -430, 1110, 322), fill="#172440")
    draw.text((SAFE_X, 154), "GÓC CÔNG NGHỆ TIỆN ÍCH", font=font(23, True), fill=accent)
    for line_no, line in enumerate(wrap(draw, title, font(48, True), SAFE_RIGHT-SAFE_X)):
        draw.text((SAFE_X, 237 + 62*line_no), line, font=font(48, True), fill="#F3F6FF")

    if index in (1, 5, 6):
        labels = {1: ("Ctrl", "+", "Shift", "+", "Esc"), 5: ("Ứng dụng khởi động", "Chọn ứng dụng quen thuộc"), 6: ("Thử lại thao tác", "Ghi lại kết quả")}[index]
        if index == 1:
            for label, x in zip(labels, (54, 191, 238, 405, 453)):
                if label != "+":
                    draw.rounded_rectangle((x, 474, x+131, 576), radius=20, fill="#223654", outline=accent, width=3)
                draw.text((x+11, 500), label, font=font(30, True), fill="#F3F6FF")
        else:
            for row, line in enumerate(labels):
                y = 458 + row*116
                draw.rounded_rectangle((54, y, 620, y+94), radius=18, fill="#223654", outline="#527293", width=2)
                draw.text((80, y+25), line, font=font(30, True), fill="#F3F6FF")
    else:
        for row, (label, length) in enumerate((("CPU", 302), ("RAM", 251), ("Ổ đĩa", 151))):
            y = 413 + row*115
            selected = highlight == row
            draw.rounded_rectangle((54, y, 614, y+99), radius=19, fill="#223654", outline="#FF6D86" if selected else "#527293", width=5 if selected else 2)
            draw.text((76, y+17), label, font=font(31, True), fill="#F3F6FF")
            draw.rounded_rectangle((220, y+43, 573, y+58), radius=6, fill="#10203A")
            draw.rounded_rectangle((220, y+43, 220+length, y+58), radius=6, fill="#FF6D86" if selected else accent)
        draw.text((56, 767), "Sơ đồ minh họa · không phải số đo", font=font(24), fill="#B7C8EA")
    draw.rounded_rectangle((51, 840, 620, 986), radius=21, fill="#1F304D")
    for line_no, line in enumerate(wrap(draw, caption, font(34, True), 510)):
        draw.text((72, 860+43*line_no), line, font=font(34, True), fill="#F3F6FF")
    draw.rounded_rectangle((54, 1033, 621, 1043), radius=4, fill="#354A66")
    draw.rounded_rectangle((54, 1033, 54+round(567*(index+1)/count), 1043), radius=4, fill=accent)
    return image

def read_voice(model, text, seconds):
    samples = np.asarray(model.infer(text, voice="Anh Khôi", temperature=0.65), dtype="<f4").reshape(-1)
    active = np.flatnonzero(np.abs(samples) > .004)
    if len(active) < RATE // 2:
        raise ValueError("Narration has insufficient audible samples")
    samples = samples[max(0, active[0]-960):min(len(samples), active[-1]+3840)]
    maximum = round((seconds-.40) * RATE)
    if len(samples) > maximum:
        ratio = len(samples) / maximum
        if ratio > 1.5:
            raise ValueError("Narration exceeds scene duration")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0", "-af", f"atempo={ratio*1.015:.6f}", "-f", "f32le", "pipe:1"], input=samples.tobytes(), check=True, stdout=subprocess.PIPE).stdout
        samples = np.frombuffer(raw, dtype="<f4")
    if len(samples) > maximum:
        raise ValueError("Narration still exceeds scene duration")
    gain = min(.13 / np.sqrt(np.mean(samples**2)), .77 / np.max(np.abs(samples)))
    return samples * gain

def music_track(duration):
    samples = np.zeros(duration * RATE, dtype=np.float32)
    notes = (130.81, 164.81, 196, 220, 146.83, 174.61, 220, 261.63)
    for i, start in enumerate(np.arange(0, duration, .60)):
        offset = round(start * RATE)
        count = min(round(.46 * RATE), len(samples)-offset)
        ramp = np.arange(count) / RATE
        note = notes[i % len(notes)]
        samples[offset:offset+count] += .007 * np.sin(2*np.pi*note*ramp) * np.exp(-8*ramp) * np.minimum(ramp/.025, 1)
    return samples

def timestamp(seconds):
    milliseconds = round(seconds * 1000)
    minutes, remainder = divmod(milliseconds, 60000)
    whole, fraction = divmod(remainder, 1000)
    return f"{minutes//60:02d}:{minutes%60:02d}:{whole:02d},{fraction:03d}"

def ass_time(seconds):
    return timestamp(seconds).replace(",", ".")[:-1]

def caption_cues(line, start, end):
    lines = textwrap.wrap(line, width=38, break_long_words=False, break_on_hyphens=False)
    blocks = ["\n".join(lines[i:i+2]) for i in range(0, len(lines), 2)]
    weights = [len(block) for block in blocks]
    elapsed = start
    for i, block in enumerate(blocks):
        following = end if i == len(blocks)-1 else elapsed + (end-start) * weights[i] / sum(weights)
        yield elapsed, following, block
        elapsed = following

def main():
    args = argparse.ArgumentParser()
    args.add_argument("--out", required=True, type=Path)
    args.add_argument("--visuals-only", action="store_true", help="Smoke-test original diagrams without downloading the voice model.")
    options = args.parse_args()
    out = options.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    duration = sum(row[0] for row in SCENES)
    assert duration == 58
    model = None
    if not options.visuals_only:
        from vieneu import Vieneu
        model = Vieneu(precision="int8")
    track = np.zeros(duration * RATE, dtype=np.float32)
    soundtrack = music_track(duration)
    active_voice = np.zeros(track.shape, dtype=bool)
    captions = []
    intervals = []
    elapsed = 0
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td)
        clips = []
        for i, (seconds, title, caption, line, highlight) in enumerate(SCENES):
            picture = art(title, caption, highlight, i, len(SCENES))
            picture_path, clip = scratch/f"frame-{i}.png", scratch/f"part-{i}.mp4"
            picture.save(picture_path)
            clips.append(f"file '{clip.name}'")
            # Subtle motion keeps the original diagram inside the portrait safe area.
            ffmpeg("-loop", 1, "-framerate", FPS, "-i", picture_path, "-frames:v", seconds*FPS,
                   "-vf", f"scale=1440:2560,zoompan=z='1+0.012*on/{seconds*FPS}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={WIDTH}x{HEIGHT}:fps={FPS}",
                   "-threads", 2, "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", 22, clip)
            cue_start, cue_end = elapsed, elapsed+seconds
            if model is not None:
                voice = read_voice(model, line, seconds)
                offset = round((elapsed+.18)*RATE)
                track[offset:offset+len(voice)] = voice
                active_voice[offset:offset+len(voice)] = True
                cue_start, cue_end = offset/RATE, (offset+len(voice))/RATE
            for start, end, block in caption_cues(line, cue_start, cue_end):
                intervals.append((start, end, block))
                captions.append(f"{len(captions)+1}\n{timestamp(start)} --> {timestamp(end)}\n{block}\n")
            elapsed += seconds

        (scratch/"clips.txt").write_text("\n".join(clips)+"\n", encoding="utf-8")
        mix = scratch/"mix.wav"
        voice_over_music_db = None
        if model is not None:
            voice_over_music_db = 20 * np.log10(np.sqrt(np.mean(track[active_voice]**2))/np.sqrt(np.mean(soundtrack[active_voice]**2)))
            assert voice_over_music_db >= 18
            with wave.open(str(mix), "wb") as audio:
                audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                audio.writeframes((np.clip(track+soundtrack, -.95, .95)*32767).astype("<i2").tobytes())
        output = out / ("CN001_VISUAL_SMOKE_TEST.mp4" if options.visuals_only else "CN001_58_GIAY_CHO_DUYET.mp4")
        audio = ("-i", mix, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "128k") if model is not None else ()
        subtitle_file = scratch/"captions.ass"
        subtitle_file.write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,DejaVu Sans,27,&H00F4F8FF,&H00F4F8FF,&H001F304D,&H001F304D,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(
            "Dialogue: 0," + ass_time(start) + "," + ass_time(end) +
            ",Narration,,0,0,0,," + r"{\pos(328,899)}" + block.replace("\n", r"\N")
            for start, end, block in intervals
        ) + "\n", encoding="utf-8")
        # Keep the short step prompt visible during quiet demonstration gaps.
        # During speech, replace it to avoid overlapping the narration captions.
        active = "+".join(f"between(t,{start:.3f},{end:.3f})" for start, end, _ in intervals)
        overlay = (
            "drawbox=x=57:y=851:w=539:h=113:color=0x1F304D:t=fill:"
            f"enable='{active}',ass={subtitle_file}"
        )
        ffmpeg("-f", "concat", "-safe", 0, "-i", scratch/"clips.txt", *audio, "-vf", overlay,
               "-c:v", "libx264", "-preset", "veryfast", "-crf", 21, "-threads", 4,
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", output)
    (out/"CN001.srt").write_text("\n".join(captions), encoding="utf-8")
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", str(output)]))
    assert abs(float(info["format"]["duration"])-duration) < .2
    assert info["streams"][0] == {"codec_type":"video","width":WIDTH,"height":HEIGHT,"avg_frame_rate":"30/1"}
    assert any(x["codec_type"] == "audio" for x in info["streams"]) == (model is not None)
    ffmpeg("-xerror", "-i", output, "-f", "null", "-")
    proof = {
        "source_url": SOURCE, "voice_rights_url": VOICE_RIGHTS, "voice_preset": "Anh Khôi" if model is not None else None,
        "music": "Original synthesized waveforms" if model is not None else None,
        "visuals": "Original educational diagrams, no native screen captures",
        "captions_burned": True,
        "caption_count": len(captions),
        "voice_over_music_db": round(float(voice_over_music_db), 2) if voice_over_music_db is not None else None,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(), "ffprobe": info,
        "published_original": "https://www.tiktok.com/@goccongnghetienich/video/7709342773861780744",
        "status": "visual_only" if options.visuals_only else "review_only",
        "publish_ready": False,
    }
    (out/"CN001_proof.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(proof, ensure_ascii=False))

if __name__ == "__main__":
    main()
