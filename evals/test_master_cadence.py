"""The frame clock used by the audio mixer must match the actual picture."""

import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np
from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import stage
finally:
    sys.path.pop(0)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
class MasterCadenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        click = self.root / "click.wav"
        samples = np.zeros((4800, 2), dtype="<i2")
        samples[960:1000] = np.random.default_rng(12).integers(-12000, 12000, (40, 1))
        with wave.open(str(click), "wb") as wav:
            wav.setparams((2, 2, stage.RATE, 0, "NONE", "not compressed"))
            wav.writeframes(samples.tobytes())
        self.click = click

    def encode(self, name, rate, frames, *, options=(), filters=None):
        out = self.root / name
        cmd = [
            "ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
            "-i", f"testsrc2=s=64x48:r={rate}",
        ]
        if filters:
            cmd += ["-vf", filters, "-fps_mode", "passthrough"]
        sp.run(cmd + ["-frames:v", str(frames), "-an", "-c:v", "libx264", "-threads", "1",
                      *options, str(out)], check=True)
        return out

    def probe(self, path):
        return json.loads(sp.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=avg_frame_rate,nb_frames,duration:frame=pts_time", "-of", "json", str(path),
        ]))

    def bed(self, seconds):
        t = np.arange(round(seconds * stage.RATE)) / stage.RATE
        tone = (0.01 * np.sin(2 * np.pi * 440 * t)).astype("f4")
        return np.column_stack([tone, tone])

    def test_irregular_picture_with_matching_average(self):
        source = self.encode("irregular.mp4", 60, 120, options=("-bf", "0"),
                             filters="select='lt(n,60)+gte(n,60)*eq(mod(n,3),2)'")
        info = self.probe(source)
        self.assertEqual(info["streams"][0], {
            "avg_frame_rate": "30/1", "nb_frames": "120", "duration": "4.000000",
        })
        # Picture 59 is displayed almost a second before the 30 fps frame clock.
        self.assertAlmostEqual(float(info["frames"][59]["pts_time"]), 59 / 60, places=5)
        movie, log = self.root / "master.mp4", self.root / "cues.json"
        cue = stage.Cue(self.click, 59, 20, 0, .1, -3, action="Synthetic contact")
        with self.assertRaisesRegex(ValueError, "constant frame rate"):
            stage.finish(source, movie, 4, 30, self.bed(4), [cue], log=log)
        self.assertFalse(movie.exists())
        self.assertFalse(log.exists())

    def test_offset_picture_rejected(self):
        source = self.encode("offset.mp4", 30, 60, options=("-output_ts_offset", "0.5"))
        self.assertAlmostEqual(float(self.probe(source)["frames"][0]["pts_time"]), 0.5)
        with self.assertRaisesRegex(ValueError, "starting at zero"):
            stage._check_picture(source, 2, 30)

    def test_constant_cadence_accepts_reordered_and_fractional_pictures(self):
        for rate in (30, Fraction(30000, 1001)):
            with self.subTest(rate=rate):
                source = self.encode(f"source-{float(rate)}.mp4", rate, 60, options=("-bf", "2"))
                seconds = float(60 / rate)
                movie = self.root / f"master-{float(rate)}.mp4"
                cue = stage.Cue(self.click, 30, 20, 0, .1, -3, action="Synthetic contact")
                stage.finish(source, movie, seconds, rate, self.bed(seconds), [cue])
                source_frames = [f["pts_time"] for f in self.probe(source)["frames"]]
                self.assertEqual([f["pts_time"] for f in self.probe(movie)["frames"]], source_frames)
                self.assertAlmostEqual(float(source_frames[30]), float(30 / rate), places=5)
                match = stage.sync_cues(movie, [cue], fps=rate)[0]
                self.assertEqual(match["evidence"], "match")
                self.assertLess(abs(match["delay_ms"]), 1)

    def test_container_clock_rounding(self):
        source = self.encode("rounded.mkv", Fraction(30000, 1001), 60, options=("-bf", "2"))
        stage._check_picture(source, 2.002, Fraction(30000, 1001))


if __name__ == "__main__":
    unittest.main()
