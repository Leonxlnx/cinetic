"""Concurrent exports must not share an intermediate picture or concat list."""

from itertools import product
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


FRAMES = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/frames.mjs"


@unittest.skipUnless(all(shutil.which(tool) for tool in ("node", "ffmpeg", "ffprobe")),
                     "requires Node and FFmpeg")
class MuxWorkspace(unittest.TestCase):
    def test_mux_leaves_other_jobs_files_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "out").mkdir()
            (root / "exports").mkdir()
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=32x48:r=10:d=0.5",
                "-f", "lavfi", "-i", "sine=duration=1", "-map", "0:v", "-c:v", "libx264",
                "part.mp4", "-map", "1:a", "sound.wav",
            ], cwd=root, check=True, capture_output=True, timeout=30)

            # Model a second invocation holding these files without racing two processes in CI.
            paths = [root / name for name in ("out/.join.txt", "out/.joined.mp4", "exports/.join.txt")]
            for audio, success in product(([], ["--audio", "sound.wav"]), (True, False)):
                with self.subTest(audio=audio, success=success):
                    for path in paths:
                        path.write_bytes(b"another job")
                    before = set(root.rglob("*"))
                    target = root / "exports" / ("master.mp4" if success else "bad.invalid")
                    result = subprocess.run([
                        "node", FRAMES, "mux", "part.mp4", "part.mp4", *audio, "--out", target,
                    ], cwd=root, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode == 0, success, result.stderr)
                    if success:
                        self.assertGreater(target.stat().st_size, 0)
                        target.unlink()
                    self.assertEqual(set(root.rglob("*")), before)
                    for path in paths:
                        self.assertEqual(path.read_bytes(), b"another job")

            # The file: prefix belongs to FFmpeg. The workspace and master share a local folder.
            for args in (["part.mp4", "part.mp4"], ["part.mp4", "--audio", "sound.wav"],
                         ["part.mp4", "part.mp4", "--audio", "sound.wav"]):
                with self.subTest(args=args):
                    target = root / "校对" / "master.mp4"
                    result = subprocess.run([
                        "node", FRAMES, "mux", *args, "--out", "file:校对/master.mp4",
                    ], cwd=root, capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertGreater(target.stat().st_size, 0)
                    self.assertEqual(set(target.parent.iterdir()), {target})
                    self.assertFalse((root / "file:校对").exists())
                    target.unlink()
                    target.parent.rmdir()

    def test_final_does_not_reuse_another_render(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = root / "out" / ".final-raw.mp4"
            raw.parent.mkdir()
            raw.write_bytes(b"another render")
            # Stand in for Remotion's render step. The mux still uses real FFmpeg.
            cli = root / "node_modules" / "@remotion" / "cli"
            cli.mkdir(parents=True)
            (cli / "package.json").write_text("{}", encoding="utf-8")
            (cli / "remotion-cli.js").write_text(
                "require('node:fs').copyFileSync('render.mp4', process.argv[5]);", encoding="utf-8")
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=32x48:r=10:d=1",
                "-f", "lavfi", "-i", "sine=duration=1", "-c:v", "libx264", "-c:a", "aac",
                "render.mp4",
            ], cwd=root, check=True, capture_output=True, timeout=30)
            result = subprocess.run(["node", FRAMES, "final"], cwd=root, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertGreater((root / "out/main.mp4").stat().st_size, 0)
            self.assertEqual(set(raw.parent.iterdir()), {raw, root / "out/main.mp4"})
            self.assertEqual(raw.read_bytes(), b"another render")

            result = subprocess.run(["node", FRAMES, "final", "--out", "file:校对/final.mp4"],
                                    cwd=root, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set((root / "校对").iterdir()), {root / "校对/final.mp4"})
            self.assertFalse((root / "file:校对").exists())
