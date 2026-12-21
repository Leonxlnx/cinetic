"""Check container traces independently of the installed FFmpeg version."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/cinetic-studio/scripts"))
try:
    import review
finally:
    sys.path.pop(0)


class ColorTraceTests(unittest.TestCase):
    def test_conflicting_container_transfer(self):
        for source in ("mov,mp4,m4a,3gp,3g2,mj2", "in#0"):
            with self.subTest(source=source), patch.object(review.subprocess, "Popen") as spawn:
                proc = spawn.return_value.__enter__.return_value
                proc.stderr = [
                    "[out#0 @ 0x456] nclx: pri 1 trc 1 matrix 1 full 0\n",
                    f"[{source} @ 0x123] nclx: pri 1 trc 2 matrix 1 full 0\n",
                    "[trace_headers @ 0x789] 72 transfer_characteristics 00000001 = 1\n",
                ]
                proc.wait.return_value = 0
                tags, errors = review.color_headers("test.mp4", {"codec_name": "h264"})
                self.assertEqual(tags["first_avc"]["transfer_characteristics"], 1)
                self.assertEqual(tags["container"].get("transfer_characteristics"), 2)
                self.assertTrue(any("container" in msg for msg in errors))
