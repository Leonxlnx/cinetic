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

    def test_empty_seek_uses_the_last_picture(self):
        # At 1 fps the final seek is at 2.7 s, past the last picture at 2 s.
        slow = "color=red:s=160x90:r=1:d=3,drawbox=color=lime:t=fill:enable='eq(n,2)'"
        # Pictures at 0, 8.5, 9 and 9.9 s, with audio continuing to 15 s.
        # Estimating the last frame from the average rate would seek to 7.5 s.
        sparse = ("color=red:s=160x90:r=10:d=10,drawbox=color=lime:t=fill:enable='eq(n,99)',"
                  "select='eq(n,0)+eq(n,85)+eq(n,90)+eq(n,99)'")
        tail = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=15", "-fps_mode", "vfr"]
        # A one-frame proxy precedes the default portrait track. Seeking to the
        # proxy's last timestamp (0 s) would repeat the red opening picture.
        proxy = ["-f", "lavfi", "-i", "color=blue:s=160x90:r=1:d=1",
                 "-map", "1:v", "-map", "0:v", "-disposition:v:0", "0", "-disposition:v:1", "default"]
        for source, extra in ((slow, []), (sparse, tail), (slow.replace("160x90", "90x160"), proxy)):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                subprocess.run([
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, *extra,
                    "-c:v", "libx264", "-bf", "0", root / "clip.mp4",
                ], check=True)
                result = subprocess.run([
                    "node", ASSETS, "sheet", "clip.mp4", "--scan", "3", "--cell", "160",
                ], cwd=root, check=True, stdout=subprocess.PIPE)
                self.assertIn(b"3 cells (0 missing)", result.stdout)
                # Centre of the third cell, clear of the labels and gutters.
                r, g, b = subprocess.check_output([
                    "ffmpeg", "-v", "error", "-i", root / "sheet.png", "-vf", "crop=1:1:436:57",
                    "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
                ])
                self.assertGreater(g, max(r, b) + 100)
