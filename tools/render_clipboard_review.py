"""Render original Windows + V diagrams over the verified narration mix."""
import argparse
import json
from pathlib import Path

from render_storage_review import ffmpeg, render, sha


STEM = "WINDOWS_V"
SOURCE_COMMIT = "9f1c33c68efeff2fc4e496c794534ae6f1170986"
SOURCE_SHA = "95fbb83da4c56892fe81b36d202e7b7c8d390f0c8c56aeef6bfde4c9d069ff3f"
AUDIO_MD5 = "MD5=19effb4009c93d76630ec61e5f1535ab"
BOUNDARIES = (0, 7, 14, 21, 28, 35, 42.5, 49.5, 58)
SCENES = (
    ("Cần dán đoạn cũ?", ("Đoạn vừa sao chép", "Đoạn đã sao chép trước", "Mở lịch sử để chọn lại")),
    ("Mở lịch sử bảng tạm", ("Đặt con trỏ tại dòng trống", "Giữ phím Windows", "Bấm V")),
    ("Bật lần đầu", ("Mở Windows + V", "Chọn Bật nếu được hỏi", "Thử với dữ liệu mẫu")),
    ("Chọn dòng đầu", ("Mở tài liệu mẫu", "Chọn dòng Báo cáo hôm nay", "Nhấn Ctrl + C")),
    ("Sao chép dòng thứ hai", ("Chọn dòng Kiểm tra thiết bị", "Nhấn Ctrl + C lần nữa", "Hai dòng có trong lịch sử")),
    ("Chọn lại đoạn cũ", ("Đặt con trỏ tại dòng trống", "Mở Windows + V", "Chọn dòng đã sao chép trước")),
    ("Kiểm tra dòng đã dán", ("Nhìn vào vị trí con trỏ", "Đọc lại đoạn vừa dán", "Đối chiếu với dòng mẫu")),
    ("Dùng máy chung?", ("Tránh sao chép mật khẩu", "Chỉ dùng dữ liệu mẫu khi thử", "Ghi nhớ Windows + V")),
)
# Words and scene order are transcribed from the pinned narration workflow.
CAPTIONS = (
    "Vừa sao chép một dòng mới, tưởng dòng cũ biến mất rồi? Trên Windows, bạn có thể mở lại danh sách để lấy đúng đoạn cần dán.",
    "Đặt con trỏ ở nơi bạn muốn dán. Giữ phím có biểu tượng Windows, rồi bấm chữ vê. Đây là lối tắt mở lịch sử bảng tạm.",
    "Nếu mới dùng lần đầu, bạn sẽ thấy nút Bật. Chọn nút này trước khi sao chép các dòng cần giữ. Thao tác này chỉ cần làm một lần.",
    "Mở một tài liệu để thử. Bôi đen dòng Báo cáo hôm nay, rồi giữ phím Control và bấm chữ xê để sao chép.",
    "Tiếp theo, bôi đen dòng Kiểm tra thiết bị, rồi sao chép thêm lần nữa. Windows lưu cả hai dòng trong lịch sử bảng tạm.",
    "Đặt con trỏ ở dòng trống, rồi nhấn Windows và chữ vê. Đoạn mới nằm phía trên. Bấm vào dòng cũ cần dán.",
    "Nhìn chỗ con trỏ vừa đứng: dòng bạn chọn đã xuất hiện. Bạn đã dán được đoạn cũ mà không phải quay lại tìm.",
    "Trên máy dùng chung, tránh sao chép mật khẩu vào bảng tạm. Lưu mẹo này để lần sau cần dán nhiều đoạn, bạn nhớ ngay Windows cộng vê.",
)


def srt_time(seconds):
    whole = int(seconds)
    return f"00:00:{whole:02},{round((seconds - whole) * 1000):03}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sha(args.source) != SOURCE_SHA:
        raise ValueError("Source MP4 SHA-256 mismatch")
    source_md5 = ffmpeg("-i", args.source, "-map", "0:a:0", "-c:a", "copy", "-f", "md5", "-").decode().strip()
    if source_md5 != AUDIO_MD5:
        raise ValueError("Source mix does not match the verified Anh Khôi AAC")
    video, audio, info = render(
        args.source, CAPTIONS, args.output, stem=STEM,
        boundaries=BOUNDARIES, scenes=SCENES, caption_top=697,
    )
    srt = args.output / f"{STEM}.srt"
    srt.write_text("".join(
        f"{i + 1}\n{srt_time(BOUNDARIES[i])} --> {srt_time(BOUNDARIES[i + 1])}\n{caption}\n\n"
        for i, caption in enumerate(CAPTIONS)
    ), encoding="utf8")
    proof = {
        "id": STEM,
        "status": "review_only",
        "approvedForPublication": False,
        "approvedForBuffer": False,
        "sourceCommit": SOURCE_COMMIT,
        "sourceSha256": SOURCE_SHA,
        "verifiedSourceAudioMd5": source_md5,
        "audioPacketHashUnchanged": audio,
        "narrationSource": "https://github.com/haidtbasaomh-blip/tiktok-cong-nghe-media/actions/runs/44905430563",
        "subtitleSha256": sha(srt),
        "sha256": sha(video),
        "framesDecoded": 1740,
        "scenes": len(SCENES),
        "captionsBurnedIn": True,
        "visualSource": "original diagrams with sample text; no Windows screenshots",
        "sourceReference": "https://support.microsoft.com/vi-vn/windows/apps/using-the-clipboard",
        "remainingReview": ["phone listening", "TikTok overlay safe area", "owner approval for final SHA"],
        "ffprobe": info,
    }
    payload = json.dumps(proof, ensure_ascii=False, indent=2)
    (args.output / "proof.json").write_text(payload + "\n", encoding="utf8")
    print(payload)


if __name__ == "__main__":
    main()
