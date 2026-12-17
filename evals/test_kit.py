"""Checks for the bundled Cinetic kit scripts."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SFX = ROOT / "skills" / "cinetic" / "kit" / "scripts" / "sfx.mjs"


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "needs Node and FFmpeg")
class SfxTests(unittest.TestCase):
    def test_beatless_audio_does_not_hang(self):
        with tempfile.TemporaryDirectory() as temp:
            silent = Path(temp) / "silent.wav"
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", str(silent),
                ],
                check=True,
            )
            result = subprocess.run(
                ["node", str(SFX), "analyze", str(silent)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no measurable pulse", result.stderr)


if __name__ == "__main__":
    unittest.main()
