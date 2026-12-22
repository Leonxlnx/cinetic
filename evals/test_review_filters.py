"""Exercise the file-backed select filter on a long edit map."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

REVIEW = Path(__file__).resolve().parents[1] / "skills/cinetic-studio/scripts/review.py"


class ReviewFilters(unittest.TestCase):
    def test_long_edit_with_reading_intervals(self):
        # Six samples per beat, spaced so the coalesced filter exceeds 16,000 characters.
        beats = [dict(frame=i, sample=i, kind="product", label="Shot", line="Title",
                      readable=i + 4, read_until=i + 11) for i in range(0, 5760, 18)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "edit.json").write_text(json.dumps(beats), encoding="utf8")
            # Encode the frame number in 16 vertical bars to catch off-by-one selections.
            bits = (np.arange(5760)[:, None] >> np.arange(16)) & 1
            rows = (bits * 255).astype(np.uint8).repeat(2, axis=1)
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray",
                "-s", "32x32", "-r", "60", "-i", "-", "-c:v", "ffv1", "clip.mkv",
            ], cwd=root, check=True, input=rows.repeat(32, axis=0).tobytes())
            result = subprocess.run([
                sys.executable, REVIEW, "clip.mkv", "--silent", "--edit", "edit.json",
                "--launch", "--width", "32", "--out", "proof",
            ], cwd=root, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            out = root / "proof"
            sheets = json.loads((out / "report.json").read_bytes())["sheets"]
            self.assertEqual(len(sheets), 1 + 14 + 64)  # Overview, edit sheets and reads.
            for sheet in sheets:
                data = np.frombuffer((out / sheet["file"]).read_bytes(), np.uint8)
                image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
                for slot, expected in enumerate(sheet["frames_in_reading_order"]):
                    row, col = divmod(slot, sheet["cols"])
                    # Each 32 px cell has a two-pixel border on every side.
                    x = 36 * col + 2
                    bars = image[36 * row + 18, x:x + 32:2]
                    actual = sum(1 << i for i, value in enumerate(bars) if value > 128)
                    self.assertEqual(actual, expected, sheet["file"])
