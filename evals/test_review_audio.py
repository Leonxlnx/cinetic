"""A silent first track must not hide the default mix."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REVIEW = Path(__file__).resolve().parents[1] / "skills/cinetic-studio/scripts/review.py"


class ReviewAudio(unittest.TestCase):
    def test_two_mixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            movie = Path(tmp) / "mixes.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=96x54:r=10:d=1",
                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-map", "0:v", "-map", "1:a", "-map", "2:a", "-t", "1",
                "-c:v", "libx264", "-c:a", "aac", "-disposition:a:0", "0",
                "-disposition:a:1", "default", str(movie),
            ], check=True)
            for track, flags in [(1, []), (0, ["--audio-track", "0"]), (1, ["--audio-track", "1"])]:
                with self.subTest(flags=flags):
                    out = Path(tmp) / ("auto" if not flags else str(track))
                    result = subprocess.run(
                        [sys.executable, str(REVIEW), str(movie), "--out", str(out), *flags],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, int(track == 0), result.stderr)
                    mix = json.loads((out / "report.json").read_text())["audio"]
                    self.assertEqual(mix["track"], track)
                    self.assertEqual(mix["channels"], 1 if track else 2)
                    self.assertEqual(mix["true_peak_dbtp"] is None, track == 0)
                    with (out / "delta.csv").open() as f:
                        peak = max(float(row["mono_peak_dbfs"]) for row in csv.DictReader(f))
                    self.assertEqual(peak > -30, track == 1)
            for track in ("-1", "2"):
                result = subprocess.run(
                    [sys.executable, str(REVIEW), str(movie), "--audio-track", track],
                    capture_output=True, text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("No audio track", result.stderr)
                self.assertFalse(movie.with_suffix(".review").exists())
