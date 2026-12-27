"""A mux destination must not replace a picture part or the mix."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


FRAMES = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/frames.mjs"


@unittest.skipUnless(all(shutil.which(tool) for tool in ("node", "ffmpeg", "ffprobe")),
                     "requires Node and FFmpeg")
class MuxInputs(unittest.TestCase):
    def test_protect_inputs_before_joining(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "out").mkdir()
            first = root / "out/main.mp4"
            second = root / "second.mp4"
            for path, color in ((first, "blue"), (second, "red")):
                subprocess.run([
                    "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                    f"color=c={color}:s=32x48:r=10:d=1", "-c:v", "libx264", str(path),
                ], check=True, timeout=30)
            mix = root / "mix.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(first), "-f", "lavfi", "-i",
                "anullsrc=r=48000:cl=stereo:d=1", "-c:v", "copy", "-c:a", "aac", str(mix),
            ], check=True, timeout=30)
            (root / "linked.mp4").hardlink_to(mix)
            inputs = {p: p.read_bytes() for p in (first, second, mix)}

            def mux(*args):
                return subprocess.run(["node", FRAMES, "mux", *args], cwd=root,
                                      capture_output=True, timeout=30)

            for opts in ([], ["--out", "out/main.mp4"], ["--out", "./second.mp4"],
                         ["--out", "file:second.mp4"], ["--audio", "mix.mp4", "--out", "linked.mp4"]):
                with self.subTest(opts=opts):
                    for path, data in inputs.items():
                        path.write_bytes(data)
                    result = mux("out/main.mp4", "second.mp4", *opts)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"overwrite", result.stderr)
                    for path, data in inputs.items():
                        self.assertEqual(path.read_bytes(), data)

            # A positional MP4 can also supply the soundtrack.
            result = mux("mix.mp4", "--audio", "mix.mp4", "--out", "scored.mp4")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(mix.read_bytes(), inputs[mix])

            # Reusing one part twice and refreshing an unrelated output are both valid.
            (root / "old.mp4").write_bytes(b"old export")
            result = mux("--out", "old.mp4", "second.mp4", "second.mp4")
            self.assertEqual(result.returncode, 0, result.stderr)
            count = subprocess.check_output([
                "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", "old.mp4",
            ], cwd=root, timeout=30)
            self.assertEqual(int(count), 20)
