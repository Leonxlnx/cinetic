"""Regression tests for sfx.mjs fit argument and --cuts parsing."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SFX = ROOT / "skills" / "cinetic" / "kit" / "scripts" / "sfx.mjs"


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "needs Node and FFmpeg")
class SfxFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.wav = Path(cls._tmp.name) / "beat.wav"
        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
                "-i", "sine=frequency=440:duration=0.05",
                "-af", "apad=pad_dur=0.45,aloop=loop=7:size=24000",
                "-t", "4", str(cls.wav),
            ],
            check=True,
        )

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _run_fit(self, *extra_args):
        result = subprocess.run(
            ["node", str(SFX), "fit", str(self.wav), "--hit", "30", "--len", "60", *extra_args],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout

    def test_omitted_cuts_does_not_inject_frame_zero(self):
        out = self._run_fit()
        self.assertNotIn("Cuts against the grid", out)

    def test_empty_and_missing_value_cuts_do_not_inject_frame_zero(self):
        for args in (("--cuts", ""), ("--cuts", "--fps", "30"), ("--cuts",)):
            with self.subTest(args=args):
                out = self._run_fit(*args)
                self.assertNotIn("Cuts against the grid", out)

    def test_sparse_comma_list_ignores_blank_entries(self):
        out = self._run_fit("--cuts", "12,,44")
        self.assertIn("of 2 within a frame", out)
        self.assertIn("frame   12", out)
        self.assertIn("frame   44", out)
        self.assertNotIn("frame    0", out)

    def test_explicit_zero_cut_is_preserved(self):
        out = self._run_fit("--cuts", "0,30")
        self.assertIn("of 2 within a frame", out)
        self.assertIn("frame    0", out)
        self.assertIn("frame   30", out)


if __name__ == "__main__":
    unittest.main()
