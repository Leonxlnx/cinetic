"""Moving sources stay in the same place while the lettering opens."""

import io
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import skia as sk
from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import footage as ft
    import fx
    import graphic as gr
    import study
finally:
    sys.path.pop(0)


def take(n=5, size=(72, 36), offset=7):
    w, h = size
    frames = np.zeros((n, h, w, 4), np.uint8)
    frames[..., 0] = np.arange(w, dtype=np.uint8)[None, None, :] * 3
    frames[..., 1] = np.arange(h, dtype=np.uint8)[None, :, None] * 5
    frames[..., 2] = np.arange(n, dtype=np.uint8)[:, None, None] * 19
    return ft._Frames(
        io.BytesIO(frames.tobytes()), size, np.arange(n) / 60, n / 60, offset
    )


def paint(image, mask, **kw):
    s = sk.Surface(72, 36)
    c = s.getCanvas()
    c.clear(0xFF3A5427)
    ft.fill(c, image, mask, **kw)
    assert c.getSaveCount() == 1
    return gr.rgb(s.makeImageSnapshot())


class ClipTests(unittest.TestCase):
    def test_presentation_clock_is_local(self):
        frames = take()
        for i in [3, 0, 4, 1, 2]:
            t = i / 60
            av = frames.at(t)
            self.assertIs(av, frames[7 + np.int32(i)])
            a = gr.rgb(av)
            self.assertEqual(a[9, 63].tolist(), [189, 45, i * 19])
            a[9, 63] = 0
            self.assertEqual(gr.rgb(av)[9, 63, 0], 189)
            self.assertEqual(frames.index(t - 1e-8), max(7, 6 + i))
        self.assertIs(frames.at(-5), frames[7])
        self.assertIs(frames.at(80), frames[11])
        with self.assertRaises(ValueError):
            frames.at(float("nan"))
        for wrong in [6, 12, 8.0, True]:
            with self.assertRaises(IndexError):
                frames[wrong]
        frames._file.close()
        with self.assertRaises(ValueError):
            frames[11]

    def test_subtract_source_ticks_before_rounding(self):
        # A reordered stream with preroll can start one tick after the origin.
        # Trimmed PTS rounded separately to 6 decimals used to skip boundaries.
        start = 1025
        raw = {
            "streams": [{"width": 128, "height": 72, "time_base": "1/15360"}],
            "packets": [{"pts": 17, "flags": "KD"}]
            + [
                {"pts": start + 256 * n, "duration": 256}
                for n in (0, 2, 1, 4, 3, 5, 6, 7, 8)
            ],
        }
        with patch.object(
            study.sp, "check_output", return_value=json.dumps(raw).encode()
        ):
            shape, seconds, total, offset = study.metadata("time.mp4", start=True)
        self.assertEqual(shape, (128, 72))
        self.assertAlmostEqual(offset, start / 15360, places=13)
        self.assertAlmostEqual(total, 0.15, places=13)
        np.testing.assert_allclose(seconds, np.arange(9) / 60, atol=1e-14, rtol=0)

    def test_working_file_limit_precedes_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "large.mp4"
            src.touch()
            with (
                patch.object(
                    ft, "metadata", return_value=((1920, 1080), np.arange(12) / 60, 0.2)
                ),
                patch.object(ft.sp, "run") as decode,
            ):
                for opts in [
                    {"first": 1, "stop": 8, "max_mib": 1},
                    {"first": 5, "stop": 4},
                    {"first": 4, "stop": 14},
                    {"first": 4, "stop": 5, "width": 1921},
                ]:
                    with (
                        self.assertRaises(ValueError),
                        ft.clip(src, folder=tmp, **opts),
                    ):
                        pass
                decode.assert_not_called()
            self.assertEqual(list(Path(tmp).iterdir()), [src])

    def test_short_decode_never_returns_a_partial_take(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "short.mp4"
            src.touch()
            with (
                patch.object(
                    ft, "metadata", return_value=((16, 16), np.arange(4) / 60, 4 / 60)
                ),
                patch.object(ft.sp, "run"),
                self.assertRaisesRegex(ValueError, "disagree"),
                ft.clip(src, 0, 4, folder=tmp),
            ):
                pass
            self.assertEqual(list(Path(tmp).iterdir()), [src])

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is optional"
    )
    def test_variable_durations_and_scrub(self):
        with tempfile.TemporaryDirectory() as tmp:
            movie = Path(tmp) / "les deux côtés.mkv"
            src = np.empty((9, 24, 48, 3), np.uint8)
            for i, frame in enumerate(src):
                frame[:] = [22 + 21 * i, 43, 211 - 21 * i]
            sp.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-n",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    "48x24",
                    "-r",
                    "25",
                    "-i",
                    "pipe:0",
                    "-an",
                    "-filter_threads",
                    "1",
                    "-vf",
                    r"select=not(eq(n\,2)+eq(n\,6))",
                    "-fps_mode",
                    "passthrough",
                    "-c:v",
                    "ffv1",
                    "-pix_fmt",
                    "bgr0",
                    "-threads",
                    "1",
                    str(movie),
                ],
                input=src.tobytes(),
                check=True,
            )
            with ft.clip(movie, 1, 6, width=24, folder=tmp) as shot:
                self.assertEqual(shot.size, (24, 12))
                self.assertAlmostEqual(shot.duration, 0.28)
                for t, k, f in [
                    (0.081, 2, 3),
                    (0.079, 1, 1),
                    (0.12, 3, 4),
                    (0.235, 4, 5),
                    (0.24, 5, 7),
                    (-1, 1, 1),
                ]:
                    self.assertEqual(shot.index(t), k)
                    plate = gr.rgb(shot.at(t))
                    self.assertTrue(np.all(plate == src[f, 0, 0]))
            with self.assertRaises(ValueError):
                shot[2]
            self.assertEqual(list(Path(tmp).iterdir()), [movie])

    def test_crop_and_art_direction(self):
        self.assertEqual(ft.framing((200, 100), (10, 15, 110, 115)), (1, -40, 15))
        self.assertEqual(
            ft.framing(
                (200, 100), (10, 15, 110, 115), focus=(0.25, 0.25), pin=(0.5, 0.9)
            ),
            (1, 10, 15),
        )
        self.assertEqual(
            ft.framing(
                (200, 100), (10, 15, 110, 115), focus=(1, 1), pin=(0, 0), zoom=2
            ),
            (2, -290, -85),
        )
        for kw in [{"pin": (0.3, -1)}, {"focus": (float("nan"), 1)}, {"zoom": 0.9}]:
            with self.assertRaises(ValueError):
                ft.framing((2, 2), (0, 0, 2, 2), **kw)

    def test_multiple_contours_and_counter(self):
        img = take()[9]
        rect = sk.Path().addRect(sk.Rect.MakeWH(72, 36))
        plate = paint(img, rect)
        np.testing.assert_array_equal(plate, gr.rgb(img))
        rect.addCircle(18, 18, 8)
        rect.setFillType(sk.PathFillType.kEvenOdd)
        window = paint(img, rect, box=(0, 0, 72, 36))
        self.assertEqual(window[18, 18].tolist(), [58, 84, 39])
        np.testing.assert_array_equal(window[:, 30:], plate[:, 30:])
        rect.toggleInverseFillType()
        with self.assertRaises(ValueError):
            paint(img, rect)

    def test_lock_or_follow_aperture_and_clip_at_edges(self):
        img = take()[9]
        a = sk.Path().addRect(sk.Rect.MakeXYWH(0, 0, 36, 18))
        b = sk.Path().addRect(sk.Rect.MakeXYWH(36, 18, 36, 18))
        shift_a = paint(img, a)
        shift_b = paint(img, b)
        np.testing.assert_array_equal(shift_a[:18, :36], shift_b[18:, 36:])
        box = (0, 0, 72, 36)
        lock = paint(img, b, box=box)
        np.testing.assert_array_equal(lock[18:, 36:], gr.rgb(img)[18:, 36:])
        self.assertNotEqual(lock[19, 39, 0], shift_b[19, 39, 0])
        clip = paint(img, b, box=(32, 8, 56, 27))
        self.assertEqual(clip[26, 56].tolist(), [58, 84, 39])
        self.assertNotEqual(clip[26, 55].tolist(), [58, 84, 39])

    def test_color_or_shader_for_alpha_coverage(self):
        img = take()[9]
        s = sk.Surface(72, 36)
        c = s.getCanvas()
        c.clear(0xFFFFFFFF)
        mask = np.ones((36, 72), np.float32)
        gr.cover(c, mask, ft.paint(img, (0, 0, 72, 36)))
        np.testing.assert_array_equal(gr.rgb(s.makeImageSnapshot()), gr.rgb(img))
        gr.cover(c, mask, np.uint32(0xFF0A899F))
        self.assertTrue(np.all(gr.rgb(s.makeImageSnapshot()) == [10, 137, 159]))


class PrintTests(unittest.TestCase):
    def test_no_backflow_on_partial_cells_or_reseek(self):
        a, b = np.indices((45, 63))
        for pitch in (2, 7, 16):
            dots = fx.Halftone(a - 3 * b, cell=pitch)
            expected = dots.at(0.49)
            old = dots.at(0)
            self.assertEqual(old.dtype, np.float32)
            self.assertFalse(old.any())
            for f in np.linspace(0.001, 1, 41):
                plate = dots.at(float(f))
                self.assertTrue(np.all(plate >= old))
                old = plate
            self.assertTrue(np.all(old == 1))
            self.assertTrue(np.array_equal(expected, dots.at(0.49)))

    def test_shared_time_in_the_read(self):
        y, x = np.indices((19, 43))
        dot = fx.Halftone(fx.Front(x), cell=9, spread=0.44, softness=0)
        protect = ((y >= 5) & (y < 13)).astype(np.float32)
        edges = dot.at(0.5, protect=protect)
        self.assertTrue(np.all(edges[5:13] == (x[5:13] <= 21)))
        self.assertTrue(np.any(edges[:5] != (x[:5] <= 21)))
        np.testing.assert_allclose(
            dot.at(0.5, protect=protect * 0.5), 0.5 * (dot.at(0.5) + edges), atol=2e-7
        )

    def test_flat_order_and_center(self):
        dot = fx.Halftone(np.zeros((22, 22)), cell=11)
        p = dot.at(0.5)
        self.assertEqual(p[5, 5], 1)
        self.assertEqual(p[0, 0], 0)
        np.testing.assert_array_equal(p[:11, :11], p[11:, 11:])

    def test_bad_field_pitch_and_exclusion(self):
        a = np.ones((7, 13))
        for kw in ({"cell": 1}, {"spread": 0}, {"spread": 0.1, "softness": 0.2}):
            with self.assertRaises(ValueError):
                fx.Halftone(a, **kw)
        with self.assertRaises(ValueError):
            fx.Halftone(fx.Front(a, cell=3))
        with self.assertRaises(ValueError):
            fx.Halftone(a).at(0.1, protect=a * 2)


if __name__ == "__main__":
    unittest.main()
