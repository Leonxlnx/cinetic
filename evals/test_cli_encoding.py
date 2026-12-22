import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "cinetic-studio" / "scripts"
FONT = next((p for p in (Path("C:/Windows/Fonts/arial.ttf"),
                         Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")) if p.exists()), None)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is required")
class CliEncoding(unittest.TestCase):
    def test_clis_print_non_ascii_names_under_legacy_stdout(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        with tempfile.TemporaryDirectory() as tmp:
            movie = Path(tmp) / "日本.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=30:d=3",
                 "-f", "lavfi", "-i", "sine=d=3", "-pix_fmt", "yuv420p", "-c:a", "aac", str(movie)],
                check=True)
            for script, extra in (("tempo.py", ["--tail", ".3"]), ("study.py", []),
                                  ("review.py", ["--silent", "--width", "64"]),
                                  ("listen.py", ["--out", "日本-listen"]),
                                  ("rhythm.py", ["--out", "日本-rhythm"])):
                with self.subTest(script=script):
                    r = subprocess.run([sys.executable, str(SCRIPTS / script), str(movie), *extra],
                                       env=env, capture_output=True, cwd=tmp)
                    self.assertEqual(r.returncode, 0, r.stderr.decode("utf8", "replace"))
                    self.assertIn("日本", r.stdout.decode("utf8"))

    @unittest.skipUnless(FONT and importlib.util.find_spec("skia") and importlib.util.find_spec("uharfbuzz"),
                         "Skia, HarfBuzz and a system sans font are required")
    def test_lettering_prints_non_ascii_font_name(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        with tempfile.TemporaryDirectory() as tmp:
            font = Path(tmp) / "フォント.ttf"
            shutil.copy(FONT, font)
            r = subprocess.run([sys.executable, str(SCRIPTS / "lettering.py"), str(font)],
                               env=env, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr.decode("utf8", "replace"))
            self.assertIn("フォント", r.stdout.decode("utf8"))


if __name__ == "__main__":
    unittest.main()
