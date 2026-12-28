"""Read back the frame numbers in join sheets cut from a finished film."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import cv2
import numpy as np

FRAMES = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/frames.mjs"


@unittest.skipUnless(shutil.which("node"), "The film kit needs Node.js")
class JoinSheetTests(unittest.TestCase):
    def test_moves_across_a_full_selection_batch(self):
        self.check_batch("proof.mkv", "-c:v", "ffv1")

    def test_turn_on_first_frame_preserves_join_numbers(self):
        # Turn the bars upside down and let the first H.264 picture turn them back.
        self.check_batch(
            "proof.mp4", "-vf", "hflip,vflip", "-c:v", "libx264", "-g", "300",
            "-sc_threshold", "0", "-bsf:v", "h264_metadata=display_orientation=insert:rotate=180",
        )

    def check_batch(self, filename, *encoding):
        # Each frame carries its number in eight black or white vertical bars.
        # A wide, short clip keeps the scaled sheets small.
        bits = (np.arange(180)[:, None] >> np.arange(8)) & 1
        pixels = np.repeat(np.repeat(bits[:, None, :], 16, axis=1), 20, axis=2)
        with tempfile.TemporaryDirectory() as folder:
            movie = Path(folder) / filename
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray",
                "-s", "160x16", "-r", "30", "-i", "-", *encoding, movie,
            ], input=(pixels * 255).astype(np.uint8).tobytes(), check=True)

            # Two lead frames, 24 in motion and four after, for 150 distinct frames.
            starts = [4, 40, 76, 112, 148]
            subprocess.run([
                "node", FRAMES, "joins", "--file", movie,
                "--at", ",".join(f"{start}+24" for start in starts), "--out", folder,
            ], cwd=folder, check=True, stdout=subprocess.DEVNULL)
            for start in starts:
                png = Path(folder) / f"proof-final-join-{start}.png"
                image = cv2.imdecode(np.frombuffer(png.read_bytes(), np.uint8), 0)
                # Six 960x96 cells per row, below a 48 px title band.
                bars = image[96::144, 60::120].reshape(30, 8)
                numbers = (bars > 128) @ (1 << np.arange(8))
                self.assertEqual(numbers.tolist(), list(range(start - 2, start + 28)))
