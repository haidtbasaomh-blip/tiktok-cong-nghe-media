#!/usr/bin/env python3
"""Report quiet intervals in rendered MP4s. Does not approve or publish videos."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess


QUIET = re.compile(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)")


def quiet_ranges(log):
    ranges = []
    for end, duration in QUIET.findall(log):
        end, duration = float(end), float(duration)
        if duration <= 0 or duration > end + 0.002:
            raise ValueError("Invalid silence interval")
        ranges.append({"start_seconds": round(max(0, end - duration), 3),
                       "end_seconds": round(end, 3),
                       "duration_seconds": round(duration, 3)})
    return ranges


def inspect(path, min_seconds):
    exact_path = path.resolve(strict=True)
    with exact_path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    video_filter = f"silencedetect=n=-45dB:d={min_seconds:g}"
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats",
                             "-xerror", "-i", str(exact_path), "-map", "0:a:0",
                             "-af", video_filter, "-f", "null", "-"],
                            check=True, capture_output=True, text=True, timeout=90)
    ranges = quiet_ranges(result.stderr)
    return {"file": exact_path.name, "sha256": digest, "filter": video_filter,
            "status": "REVIEW_LONG_AUDIO_GAPS" if ranges else "NO_LONG_AUDIO_GAPS_DETECTED",
            "quiet_intervals": ranges}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--min-seconds", type=float, default=3)
    options = parser.parse_args(argv)
    if not math.isfinite(options.min_seconds) or options.min_seconds <= 0:
        parser.error("--min-seconds must be finite and greater than zero")

    items = []
    status = 0
    for path in options.files:
        try:
            result = inspect(path, options.min_seconds)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            detail = getattr(error, "stderr", None) or str(error)
            result = {"file": path.name, "status": "QA_EXECUTION_ERROR", "error": detail.strip()[-450:]}
            status = 2
        else:
            if result["quiet_intervals"] and status == 0:
                status = 1
        items.append(result)

    print(json.dumps({"approval": "NOT_EVALUATED", "results": items}, ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
