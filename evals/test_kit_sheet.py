"""Check the lifetime of frames sampled from local videos."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ASSETS = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/assets.mjs"


@unittest.skipUnless(shutil.which("node"), "The film kit needs Node.js")
class AssetSheetTests(unittest.TestCase):
    def test_sampled_frames_are_removed_even_when_output_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=160x90:d=1",
                "-c:v", "libx264", root / "clip.mp4",
            ], check=True)
            for output in ("sheet.png", "sheet.invalid"):
                with self.subTest(output=output):
                    scratch = root / (output + ".tmp")
                    scratch.mkdir()
                    keep = scratch / "cinetic-sheet-prior.png"
                    keep.write_bytes(b"keep")
                    result = subprocess.run([
                        "node", ASSETS, "sheet", "clip.mp4", "--scan", "3", "--out", output,
                    ], cwd=root, capture_output=True, env={
                        **os.environ, "TMPDIR": str(scratch), "TMP": str(scratch), "TEMP": str(scratch),
                    })
                    if output == "sheet.png":
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn(b"3 cells (0 missing)", result.stdout)
                        self.assertTrue((root / output).read_bytes().startswith(b"\x89PNG"))
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(b"sheet: ffmpeg failed", result.stderr)
                    self.assertEqual(list(scratch.iterdir()), [keep])
                    self.assertEqual(keep.read_bytes(), b"keep")

    def test_scan_includes_the_last_picture_of_a_low_rate_clip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # The last requested time is 2.7 s. The last picture starts at 2 s.
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "color=red:s=160x90:r=1:d=3,drawbox=color=lime:t=fill:enable='eq(n,2)'",
                "-c:v", "libx264", root / "slow.mp4",
            ], check=True)
            subprocess.run([
                "node", ASSETS, "sheet", "slow.mp4", "--scan", "3", "--cell", "160",
            ], cwd=root, check=True, stdout=subprocess.PIPE)
            # Centre of the third cell, clear of the labels and gutters.
            r, g, b = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", root / "sheet.png", "-vf", "crop=1:1:436:57",
                "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
            ])
            self.assertGreater(g, max(r, b) + 100)
