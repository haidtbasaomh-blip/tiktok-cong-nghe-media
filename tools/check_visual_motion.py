#!/usr/bin/env python3
"""Flag near-static stretches in rendered previews without changing approval state.

The default crop excludes the usual title and lower subtitle region. Use --full-frame
only when subtitles and overlays do not mask motion in the actual content.
The detector is a review aid: deliberate holds may be valid.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys


MARKER = re.compile(r"lavfi\.freezedetect\.freeze_(start|end):\s*([0-9.]+)")


def checked_command(argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise ValueError(f"{argv[0]} exited {result.returncode}: {result.stderr.strip()[-500:]}")
    return result


def frozen_ranges(log, duration):
    ranges = []
    start = None
    for marker, value in MARKER.findall(log):
        second = float(value)
        if marker == "start":
            if start is not None or not 0 <= second < duration:
                raise ValueError("Invalid freeze start in FFmpeg log")
            start = second
        else:
            if start is None or not start <= second <= duration + 0.1:
                raise ValueError("Invalid freeze end in FFmpeg log")
            ranges.append((start, min(second, duration)))
            start = None
    if start is not None:
        ranges.append((start, duration))
    return [{"start_seconds": round(a, 3), "end_seconds": round(b, 3),
             "duration_seconds": round(b - a, 3)} for a, b in ranges]


def inspect(path, min_seconds, full_frame):
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError("Expected a regular local file")
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()

    probe = checked_command(["ffprobe", "-v", "error", "-select_streams", "v:0",
                             "-show_entries", "stream=duration:format=duration",
                             "-of", "json", str(path)])
    info = json.loads(probe.stdout)
    streams = info.get("streams") or []
    if not streams:
        raise ValueError("No video stream")
    raw_duration = streams[0].get("duration")
    if raw_duration in (None, "N/A"):
        raw_duration = (info.get("format") or {}).get("duration")
    duration = float(raw_duration)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid video duration")

    crop = "" if full_frame else "crop=iw:ih*0.55:0:ih*0.18,"
    video_filter = f"{crop}freezedetect=n=-48dB:d={min_seconds:g}"
    check = checked_command(["ffmpeg", "-nostdin", "-hide_banner", "-nostats",
                             "-xerror", "-i", str(path), "-map", "0:v:0",
                             "-vf", video_filter, "-an", "-f", "null", "-"])
    ranges = frozen_ranges(check.stderr, duration)
    return {"file": path.name, "sha256": digest, "duration_seconds": duration,
            "min_freeze_seconds": min_seconds, "filter": video_filter,
            "near_static_segments": ranges,
            "status": "REVIEW_STATIC_SEGMENTS" if ranges else "NO_STATIC_SEGMENTS_DETECTED"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--min-seconds", type=float, default=3.0)
    parser.add_argument("--full-frame", action="store_true",
                        help="inspect the entire frame, including titles and subtitles")
    options = parser.parse_args(argv)
    if not math.isfinite(options.min_seconds) or options.min_seconds <= 0:
        parser.error("--min-seconds must be finite and greater than zero")

    results = []
    status = 0
    for path in options.files:
        try:
            result = inspect(path, options.min_seconds, options.full_frame)
        except (OSError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
            result = {"file": path.name, "status": "QA_EXECUTION_ERROR", "error": str(error)}
            status = 2
        else:
            if result["near_static_segments"] and status == 0:
                status = 1
        results.append(result)
    print(json.dumps({"approval": "NOT_EVALUATED", "results": results},
                     ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    sys.exit(main())
