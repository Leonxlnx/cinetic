"""The stereo master keeps the source picture and checks the decoded AAC."""

import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import stage
finally:
    sys.path.pop(0)


class HeadroomTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pict = self.root / "source.mp4"
        self.pict.write_bytes(b"untouched")
        self.movie = self.root / "result.mp4"
        self.log = self.root / "contacts.json"
        self.commands = []

    def mux(self, command, *, input, check):
        self.assertTrue(check)
        self.assertEqual(input, b"mix")
        self.assertEqual(command[command.index("-i") + 1], str(self.pict.resolve()))
        self.assertEqual(command[command.index("-c:v") + 1], "copy")
        self.commands.append(command[command.index("-af") + 1])
        target = Path(command[-1])
        self.assertFalse(target.exists())
        target.write_bytes(f"try {len(self.commands)}".encode("ascii"))

    def master(self, sequence, **kwargs):
        loud = {
            key: "-1"
            for key in (
                "input_i",
                "input_lra",
                "input_tp",
                "input_thresh",
                "target_offset",
            )
        }
        with (
            patch.object(stage, "_check_picture"),
            patch.object(stage, "mix_audio"),
            patch.object(
                stage, "_meter", return_value=(loud, b"mix", ["-i", "pipe:0"])
            ),
            patch.object(stage.sp, "run", self.mux),
            patch.object(stage, "_decoded_peak", side_effect=sequence),
        ):
            return stage.finish(
                self.pict, self.movie, 1, 60, None, log=self.log, **kwargs
            )

    def test_decoded_picture_and_gain(self):
        info = self.master([-0.8, -1.3])
        self.assertEqual(self.movie.read_bytes(), b"try 2")
        self.assertEqual(self.log.read_text("utf8"), "[]")
        self.assertEqual(self.pict.read_bytes(), b"untouched")
        self.assertEqual(
            info, {"true_peak_dbtp": -1.3, "trim_db": -0.45, "attempts": 2}
        )
        self.assertEqual(
            self.commands[1], self.commands[0] + ",aresample=48000,volume=-0.450dB"
        )
        with self.assertRaises(FileExistsError):
            self.master([-3.0])
        self.assertEqual(self.movie.read_bytes(), b"try 2")

    def test_passes_without_gain_reduction(self):
        info = self.master([-1.9], max_peak=-1.9)
        self.assertEqual(info["trim_db"], 0)
        self.assertEqual(info["attempts"], 1)
        self.assertNotIn("volume=", self.commands[0])

    def test_failed_encodes_are_not_published(self):
        for value in (1, math.nan, -31):
            with self.assertRaises(ValueError):
                self.master([-1.2], max_peak=value)
        with self.assertRaises(ValueError):
            self.master([-0.5] * 4)
        self.assertEqual(len(self.commands), 4)
        self.assertEqual(list(self.root.iterdir()), [self.pict])

    def test_ebur_summary(self):
        with patch.object(stage.sp, "run") as process:
            process.return_value.stderr = (
                b"Peak: -5.8 dBFS\nSummary:\n  Peak:    -0.8 dBFS"
            )
            self.assertEqual(stage._decoded_peak(self.movie), -0.8)
            process.return_value.stderr = b"Summary:\nPeak: -inf dBFS"
            with self.assertRaises(ValueError):
                stage._decoded_peak(self.movie)


if __name__ == "__main__":
    unittest.main()
