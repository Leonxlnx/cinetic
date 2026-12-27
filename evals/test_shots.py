"""Joining approved silent picture ranges should never rescan for alternatives."""

import json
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


def info(frames=2, *, pts=0, dts=0, flags="K__", audio=False, **fields):
    track = {
        "codec_type": "video",
        "codec_name": "h264",
        "extradata_hash": "SHA256:one",
        "nb_frames": str(frames),
        "avg_frame_rate": "60/1",
        "duration": str(frames / 60),
        "time_base": "1/15360",
        "width": 1080,
        "color_primaries": "bt709",
        **fields,
    }
    tracks = [track]
    if audio:
        tracks.append({"codec_type": "audio"})
    return json.dumps({"streams": tracks, "packets": [{"pts": pts, "dts": dts, "flags": flags}]})


class ShotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = self.root / "new 'take' µ.mp4"
        self.b = self.root / "b.mp4"
        self.out = self.root / "output.mp4"
        self.a.write_bytes(b"right")
        self.b.write_bytes(b"left")
        self.cuts = [(0, 3, self.b), (3, 5, self.a)]

    def test_explicit_choices(self):
        def join(parts, work, filename, rate, count, *, first_dts):
            self.assertEqual(first_dts, -512)
            self.assertEqual((filename, rate, count), (self.out, 60, 5))
            self.assertEqual([p.parent for p, _ in parts], [work, work])
            self.assertEqual(
                [(p.read_bytes(), n) for p, n in parts], [(b"left", 3), (b"right", 2)]
            )
            self.assertEqual([p.name for p, _ in parts], ["shot-0.mp4", "shot-1.mp4"])
            self.assertNotEqual(work, self.root)

        with patch.object(
            stage.sp, "check_output", side_effect=[info(3, dts=-512), info()]
        ) as probe:
            with patch.object(stage, "_assemble", side_effect=join) as recipe:
                self.assertEqual(stage.stitch(iter(self.cuts), self.out), 5)
                recipe.assert_called_once()
            for call in probe.call_args_list:
                command = call.args[0]
                self.assertEqual(
                    command[command.index("-protocol_whitelist") + 1], "file"
                )
                self.assertNotIn(str(self.a), command)
        self.assertEqual(set(self.root.iterdir()), {self.a, self.b})

    def test_short_opener_uses_later_decode_delay(self):
        with (
            patch.object(stage.sp, "check_output", side_effect=[info(), info(3, dts=-512)]),
            patch.object(stage, "_assemble") as join,
        ):
            stage.stitch([(0, 2, self.a), (2, 5, self.b)], self.out)
        self.assertEqual(join.call_args.kwargs["first_dts"], -512)

    def test_reject_time_or_destination_errors_before_copying(self):
        with patch.object(stage.shutil, "copyfile") as copy:
            for cuts in [
                [],
                [(1, 2, self.a)],
                [(0, 0, self.a)],
                [(0, 2.0, self.a)],
                [(0, True, self.a)],
                [(0, 3, self.a), (4, 5, self.b)],
                [(0, 3, self.a), (2, 5, self.b)],
            ]:
                with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                    stage.stitch(cuts, self.out)
            for fps in [-1, 0, float("inf"), float("nan")]:
                with self.assertRaises(ValueError):
                    stage.stitch(self.cuts, self.out, fps=fps)
            with self.assertRaises(FileNotFoundError):
                stage.stitch([(0, 1, self.out)], self.out)
            with self.assertRaises(FileExistsError):
                stage.stitch(self.cuts, self.a)
            copy.assert_not_called()
        self.assertEqual(self.a.read_bytes(), b"right")

    def test_reject_mixed_shots(self):
        for wrong in [
            info(3),
            info(flags="__"),
            info(pts=1),
            info(audio=True),
            info(extradata_hash=None),
            info(extradata_hash="SHA256:two"),
            info(codec_name="hevc"),
            info(avg_frame_rate="30/1"),
            info(duration="1"),
            info(width=1920),
            info(color_primaries="bt2020"),
            info(time_base="1/60000"),
        ]:
            with self.subTest(case=wrong):
                with (
                    patch.object(
                        stage.sp, "check_output", side_effect=[info(3), wrong]
                    ),
                    patch.object(stage, "_assemble") as recipe,
                ):
                    with self.assertRaises(ValueError):
                        stage.stitch(self.cuts, self.out)
                    recipe.assert_not_called()
                self.assertEqual(set(self.root.iterdir()), {self.a, self.b})


if __name__ == "__main__":
    unittest.main()
