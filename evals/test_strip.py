"""Check both ends of a contact strip without installing Remotion."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

FRAMES = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/frames.mjs"


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class Strip(unittest.TestCase):
    def test_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            movie = Path(tmp) / "last half second.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=160x90:r=30:d=3",
                "-vf", "drawbox=t=fill:c=red:enable='lt(t,2.5)'", str(movie),
            ], check=True)
            strip = Path(tmp) / "strip.jpg"
            cmd = ["node", str(FRAMES), "strip", str(movie), "--out", str(strip)]
            for rate in (12, 15, 60):
                with self.subTest(rate=rate):
                    subprocess.run([*cmd, "--dur", "3", "--fps", str(rate)], check=True)
                    pixels = subprocess.check_output([
                        "ffmpeg", "-v", "error", "-i", str(strip), "-vf", "scale=6:6",
                        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
                    ])
                    self.assertGreater(pixels[0], 180)
                    self.assertGreater(pixels[-1], 180)
            before = strip.read_bytes()
            for flags in (["--dur", "0"], ["--fps", "-2"], ["--fps", "NaN"], ["--dur"]):
                result = subprocess.run([*cmd, *flags], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(strip.read_bytes(), before)
