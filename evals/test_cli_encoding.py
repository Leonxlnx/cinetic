import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "cinetic-studio" / "scripts"


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is required")
class CliEncoding(unittest.TestCase):
    def test_clis_print_non_ascii_names_under_legacy_stdout(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        with tempfile.TemporaryDirectory() as tmp:
            movie = Path(tmp) / "日本.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=30:d=3",
                 "-pix_fmt", "yuv420p", str(movie)], check=True)
            for script, extra in (("tempo.py", ["--tail", ".3"]), ("study.py", []),
                                  ("review.py", ["--silent", "--width", "64"])):
                with self.subTest(script=script):
                    r = subprocess.run([sys.executable, str(SCRIPTS / script), str(movie), *extra],
                                       env=env, capture_output=True)
                    self.assertEqual(r.returncode, 0, r.stderr.decode("utf8", "replace"))
                    self.assertIn("日本", r.stdout.decode("utf8"))


if __name__ == "__main__":
    unittest.main()
