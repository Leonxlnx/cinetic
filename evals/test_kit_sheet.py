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
