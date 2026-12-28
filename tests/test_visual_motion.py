import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.check_visual_motion import frozen_ranges


TOOL = Path(__file__).resolve().parents[1] / "tools/check_visual_motion.py"


class MotionTests(unittest.TestCase):
    def test_ranges_include_static_tail(self):
        log = """
        [freezedetect] lavfi.freezedetect.freeze_start: 0
        [freezedetect] lavfi.freezedetect.freeze_end: 5.5
        [freezedetect] lavfi.freezedetect.freeze_start: 9
        """
        self.assertEqual(frozen_ranges(log, 14), [
            {"start_seconds": 0, "end_seconds": 5.5, "duration_seconds": 5.5},
            {"start_seconds": 9, "end_seconds": 14, "duration_seconds": 5},
        ])

    def test_invalid_end_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid freeze end"):
            frozen_ranges("lavfi.freezedetect.freeze_end: 4", 8)

    def test_bad_file_does_not_hide_independent_result(self):
        with tempfile.TemporaryDirectory() as folder:
            absent = Path(folder) / "absent.mp4"
            bad = Path(folder) / "bad.mp4"
            bad.write_bytes(b"not video")
            result = subprocess.run([sys.executable, str(TOOL), str(absent), str(bad)],
                                    check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual(report["approval"], "NOT_EVALUATED")
        self.assertEqual([x["status"] for x in report["results"]], ["QA_EXECUTION_ERROR"] * 2)


if __name__ == "__main__":
    unittest.main()
