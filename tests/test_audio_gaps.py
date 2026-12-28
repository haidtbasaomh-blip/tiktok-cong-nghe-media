import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

from tools import check_audio_gaps as qa


class AudioGapTests(unittest.TestCase):
    def test_closed_intervals_include_the_final_quiet_tail(self):
        log = ("silence_end: 8.166 | silence_duration: 4.408\n"
               "silence_end: 56 | silence_duration: 6.286")
        self.assertEqual(qa.quiet_ranges(log), [
            {"start_seconds": 3.758, "end_seconds": 8.166, "duration_seconds": 4.408},
            {"start_seconds": 49.714, "end_seconds": 56, "duration_seconds": 6.286},
        ])

    def test_invalid_log_interval_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Invalid silence interval"):
            qa.quiet_ranges("silence_end: 1 | silence_duration: 4")

    def test_audio_failure_does_not_hide_the_other_file(self):
        accepted = {"file": "valid.mp4", "status": "NO_LONG_AUDIO_GAPS_DETECTED",
                    "quiet_intervals": []}
        failure = subprocess.CalledProcessError(1, "ffmpeg", stderr="No audio stream")
        with (
            patch.object(qa, "inspect", side_effect=[failure, accepted]),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(qa.main(["no-audio.mp4", "valid.mp4"]), 2)
        report = json.loads(out.getvalue())
        self.assertEqual(report["approval"], "NOT_EVALUATED")
        self.assertEqual(report["results"][0]["status"], "QA_EXECUTION_ERROR")
        self.assertEqual(report["results"][1], accepted)


if __name__ == "__main__":
    unittest.main()
