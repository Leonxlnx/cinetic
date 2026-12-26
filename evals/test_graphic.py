"""Visible type, moving masks, reversible motion and bad-input checks."""

import json
import math
import sys
import unittest
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import skia as sk
from studio import SKILL, example_font

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import fx
    import graphic as g
    import graphic_study as gs
    import kinetic as kt
    import lettering as lt
    import motion as mo
    import study
finally:
    sys.path.pop(0)


def pixels(draw, frame=(800, 450)):
    surface = sk.Surface(*frame)
    canvas = surface.getCanvas()
    canvas.clear(0xFF000000)
    draw(canvas)
    return surface.makeImageSnapshot().toarray()[:, :, :3]


WHITE = sk.Paint(AntiAlias=True, Color=0xFFFFFFFF)
BLACK = sk.Paint(AntiAlias=True, Color=0xFF000000)


class RasterTests(unittest.TestCase):
    def test_pixel_seam(self):
        black = np.zeros((60, 120, 3), np.uint8)
        ink = black.copy()
        ink[:, 47:49, 2] = 239
        ink[7, 42, 0] = 6
        exact = g.seam(black, ink)
        self.assertEqual(exact["max"], 239)
        self.assertEqual(exact["changed"], 121)
        self.assertEqual(exact["bounds"], (42, 0, 49, 60))
        crop = g.seam(ink, black, region=(20, 7, 55, 10), tolerance=6)
        self.assertEqual(crop["bounds"], (47, 7, 49, 10))
        self.assertEqual(crop["fraction"], 2 / 35)
        self.assertEqual(crop["mean"], (239 * 6 + 6) / 105)
        same = g.seam(ink, black, region=(55, 0, 80, 60))
        self.assertEqual(same["max"], 0)
        self.assertIsNone(same["bounds"])
        self.assertEqual(g.seam(black[..., 2], ink[..., 2])["changed"], 120)

    def test_seam_proof(self):
        import tempfile
        from pathlib import Path

        size = (19, 50)
        a = np.zeros(size, np.uint8)
        b = a.copy()
        b[4:6] = 39
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "seam.png"
            self.assertEqual(g.seam(a, b, proof=out)["max"], 39)
            with self.assertRaises(FileExistsError):
                g.seam(a, b, proof=out)
            result = g.rgb(sk.Image.MakeFromEncoded(out.read_bytes()))
            self.assertEqual(result.shape, (19, 150, 3))
            self.assertEqual(result[4, ::50, 0].tolist(), [0, 39, 156])
            red = np.stack((a, a, b), axis=2)
            blue = red[..., ::-1]
            color = out.with_name("rgb.png")
            g.seam(blue, red, region=(2, 2, 20, 10), proof=color)
            proof = g.rgb(sk.Image.MakeFromEncoded(color.read_bytes()))
            self.assertEqual(proof.shape, (8, 54, 3))
            self.assertEqual(
                proof[2, ::18].tolist(), [[39, 0, 0], [0, 0, 39], [156] * 3]
            )

    def test_seam_rejects_bad_inputs(self):
        a = np.ones((3, 5), np.uint8)
        for option in (
            {"region": (1, 0, 9, 3)},
            {"region": (2.0, 1, 4, 2)},
            {"tolerance": -1},
        ):
            with self.assertRaises(ValueError):
                g.seam(a, a, **option)
        with self.assertRaises(ValueError):
            g.seam(a, a[:, :-1])
        for b in (a.astype(float), a[..., None], np.zeros((0, 5), np.uint8)):
            with self.assertRaises(ValueError):
                g.seam(a, b)
            with self.assertRaises(ValueError):
                g.seam(b, b)

    def test_packed_independent_rgb(self):
        from unittest.mock import patch

        rgb = np.array(
            [[[21, 100, 235], [231, 95, 10]], [[94, 1, 21], [0, 0, 0]]], np.uint8
        )
        for bgra in (False, True):
            mode = (
                sk.ColorType.kBGRA_8888_ColorType
                if bgra
                else sk.ColorType.kRGBA_8888_ColorType
            )
            data = np.full((2, 2, 4), 255, np.uint8)
            data[:, :, :3] = rgb[:, :, ::-1] if bgra else rgb
            img = sk.Image.fromarray(data, colorType=mode)
            a = g.rgb(img)
            self.assertTrue(a.flags.c_contiguous)
            self.assertEqual(a.dtype, np.uint8)
            np.testing.assert_array_equal(a, rgb)
            a.fill(0)
            with patch.dict(sys.modules, {"cv2": None}):
                np.testing.assert_array_equal(g.rgb(img), rgb)

    def test_translucent_source_rejected(self):
        surface = sk.Surface(40, 20)
        surface.getCanvas().clear(0xF0172345)
        with self.assertRaises(ValueError):
            g.rgb(surface.makeImageSnapshot())
        surface.getCanvas().clear(0xFF172345)
        picture = surface.makeImageSnapshot()
        expected = picture.toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        np.testing.assert_array_equal(g.rgb(picture), expected[..., :3])


class Typesetting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font = example_font(None)

    def title(self, line, **kwargs):
        return kt.title(self.font, line, frame=(800, 450), size=92, **kwargs)

    def test_phrase_can_move_independently_of_the_new_ink(self):
        parts = ["How do you", "search", "for a sound?"]
        phrase = kt.Phrase(self.title(" ".join(parts)), parts)
        times = (2, 26, 44)

        def at(t, half=3):
            return phrase.read(
                t, times, half=half, offset=(0, 37), balance=True, move=26, lead=6
            )

        self.assertAlmostEqual(at(20)[0].dx, phrase.shifts[0])
        self.assertAlmostEqual(at(20.0001)[0].dx, at(20)[0].dx, places=6)
        self.assertAlmostEqual(at(64)[0].dx, 0)
        self.assertAlmostEqual(at(63.9999)[0].dx, 0)
        self.assertEqual(len(at(25.99)), 1)
        self.assertEqual(len(at(26)), 2)
        self.assertAlmostEqual(at(26)[1].dy, 37)
        self.assertGreater(at(28, 4)[1].dy, at(28, 2)[1].dy)
        self.assertAlmostEqual(at(28, 4)[1].dx, at(28, 2)[1].dx)
        for t in (12, 31.5, 40, 40.25, 45, 54, 80):
            masked = phrase.at(t, times, duration=12, lead=6, move=26)
            for i, unit in enumerate(at(t)):
                self.assertAlmostEqual(unit.dx, masked[i].dx)
        for unit in at(65):
            self.assertEqual((unit.dx, unit.dy, unit.remaining), (0, 0, 0))
        for bad in (0, -2, math.inf, math.nan):
            with self.assertRaises(ValueError):
                phrase.read(44, times, half=2, balance=True, move=bad)
        with self.assertRaises(ValueError):
            phrase.read(44, times, half=2, move=10)

    def test_existing_half_life_has_the_same_centering_curve(self):
        phrase = kt.Phrase(self.title("Three short words"))
        times = (4, 17, 26)
        for t in (4, 15, 17, 24.5, 26, 30, 43, 62):
            old = phrase.read(t, times, half=3, balance=True, lead=2)

            def left(age):
                return (2 ** (7 - max(0, min(7, age / 3))) - 1) / 127

            x, y, z = phrase.shifts
            expected = (x - y) * left(t - 15) + (y - z) * left(t - 24)
            for unit in old:
                self.assertEqual(unit.dx, expected)

    def test_exact_spacing_return_and_scrubbing(self):
        for first, last in [
            ("All in sync", "All in perfect sync"),
            ("All sync", "All in sync"),
            ("All in sync", "All sync"),
            ("All in in sync", "All in sync"),
        ]:
            with self.subTest(first=first, last=last):
                a, b = self.title(first), self.title(last, center=(0.53, 0.58))
                space = g.Slot(a, "All", "sync", to=b)
                poses = [space.at(i) for i in [0.0, 0.45, 1.0, 0.45, 0.0]]
                self.assertEqual(poses[1].center, poses[3].center)
                self.assertEqual(poses[0].center, poses[-1].center)
                for target, incoming in ((a, False), (b, True)):
                    pos = space.at(float(incoming))

                    def draw(c, pos=pos, space=space, incoming=incoming):
                        pos.draw(c, WHITE)
                        space.insert(c, pos, WHITE, incoming=incoming)

                    expected = pixels(
                        lambda c, target=target: c.drawPath(target.path, WHITE)
                    )
                    actual = pixels(draw)
                    self.assertLess(
                        float(np.abs(actual.astype(float) - expected).mean()), 0.05
                    )
                    self.assertAlmostEqual(pos.baseline, target.baseline)
                    self.assertAlmostEqual(pos.center[1], target.anchor()[1])

    def test_emphasis_respects_real_width_pin_and_original_baseline(self):
        line = self.title("Press a little harder")
        word = line.select("little")
        for size in (68, 127):
            change = kt.title(
                self.font, line.text, frame=(800, 450), center=(0.45, 0.28), size=size
            ).select("little")
            for pin in (0, 0.37, 0.5, 1):
                rest, active = g.emphasize(line, change, pin=pin)
                a, _, b, _ = word.ink
                x_min, y, x_max, h = change.ink
                diff = x_max - x_min - (b - a)
                shift = line.baseline - change.baseline
                rect = active.computeTightBounds()
                self.assertAlmostEqual(
                    rect.left() + pin * rect.width(), a + pin * (b - a), 3
                )
                self.assertAlmostEqual(rect.top(), y + shift, 3)
                self.assertAlmostEqual(rect.bottom(), h + shift, 3)
                expected = sk.Path()
                expected.addPath(line.select("Press a").path, -pin * diff, 0)
                expected.addPath(line.select("harder").path, (1 - pin) * diff, 0)
                self.assertEqual(rest, expected)

    def test_emphasis_keeps_other_occurrences_and_whole_clusters(self):
        line = self.title("Cafe\u0301 by Cafe\u0301")
        group = line.select("Cafe\u0301", 1)
        rest, same = g.emphasize(line, group, occurrence=1)
        self.assertEqual(rest, line.select("Cafe\u0301 by").path)
        self.assertEqual(same, group.path)
        with self.assertRaises(ValueError):
            g.emphasize(line, replace(group, text="Cafe"), occurrence=1)
        rest, whole = g.emphasize(line, line.select(line.text))
        self.assertTrue(rest.isEmpty())
        self.assertEqual(whole, line.select(line.text).path)
        for args in (
            {"pin": math.nan},
            {"pin": 1.01},
            {"occurrence": -1},
            {"occurrence": 0.5},
            {"occurrence": 2},
        ):
            with self.assertRaises(ValueError):
                g.emphasize(line, group, **args)
        with self.assertRaises(ValueError):
            g.emphasize(line, replace(group, path=sk.Path()))

    def test_emphasis_uses_physical_sides_and_rejects_an_overlapping_neighbor(self):
        # Reverse logical order without relying on the test font's script coverage.
        a = self.title("A by B")
        original = a.select("by")
        other = self.title("A by B", tracking=0.1).select("by")
        left = replace(a.select("A"), start=5)
        right = replace(a.select("B"), start=0)

        def visual(first):
            return SimpleNamespace(
                baseline=a.baseline,
                select=a.select,
                clusters=(right, *a.clusters[1:-1], first),
            )

        rest, focus = g.emphasize(visual(left), other, pin=1)
        diff = (
            focus.computeTightBounds().width()
            - original.path.computeTightBounds().width()
        )
        self.assertAlmostEqual(rest.computeTightBounds().left(), left.ink[0] - diff, 3)
        self.assertAlmostEqual(rest.computeTightBounds().right(), right.ink[2], 3)
        with self.assertRaisesRegex(ValueError, "overlaps"):
            g.emphasize(visual(replace(left, path=original.path)), other)

    def test_pins_margins_and_masks(self):
        start = self.title("the the")
        end = self.title("the other the")
        space = g.Slot(start, "the", "the", to=end)
        rest = space.at()
        self.assertAlmostEqual(rest.start, start.select("the").ink[2])
        self.assertAlmostEqual(rest.stop, start.select("the", 1).ink[0])
        for k in range(9):
            share = k / 8
            view = space.at(extra=127, left_share=share, safe=(20, 20, 780, 430))
            self.assertAlmostEqual(view.start, rest.start - 127 * share)
            self.assertAlmostEqual(view.width, rest.width + 127)
            self.assertAlmostEqual(view.center[0], rest.center[0] + (0.5 - share) * 127)
            x_min, t, x_max, b = view.box(70, pad=2)
            self.assertAlmostEqual(x_max - x_min, view.width - 4)
            self.assertAlmostEqual(b - t, 70)
        surface = sk.Surface(800, 450)
        c = surface.getCanvas()
        with self.assertRaises(ValueError):
            space.insert(c, rest, WHITE, incoming=True)
        n = c.getSaveCount()
        space.insert(c, rest, WHITE, incoming=True, clip=rest.box(50))
        self.assertEqual(c.getSaveCount(), n)
        for bad in (
            lambda: space.at(extra=920, safe=(0, 0, 800, 450)),
            lambda: space.at(extra=-100),
            lambda: space.at(left_share=1.2),
            lambda: space.at(math.nan),
            lambda: rest.box(10, pad=rest.width),
            lambda: space.insert(c, rest, WHITE, incoming=True, clip=(0, 0, 800, 450)),
        ):
            with self.assertRaises(ValueError):
                bad()
        self.assertEqual(c.getSaveCount(), n)

    def test_cannot_split_ink_or_substitute_the_held_shape(self):
        a = self.title("A large gap")
        for before, after in (
            ("X", "gap"),
            ("A", "ga"),
            ("A large", "large gap"),
            ("", "gap"),
        ):
            with self.assertRaises(ValueError):
                g.Slot(a, before, after)
        b = kt.title(self.font, "A new gap", frame=(800, 450), size=95)
        with self.assertRaises(ValueError):
            g.Slot(a, "A", "gap", to=b)
        # A controlled cluster, independent of which ligatures a platform font has.
        cluster = replace(a.clusters[0], text="A ")
        sample = SimpleNamespace(text=a.text, clusters=(cluster, *a.clusters[1:]))
        with self.assertRaisesRegex(ValueError, "cluster"):
            g.Slot(sample, "A", "gap")

    def test_curved_line_returns_to_the_shaped_ink(self):
        phrase = self.title("Cafe\u0301 by the river")
        x, y = phrase.anchor()
        straight = mo.Polyline([(x - 350, y), (x + 350, y)])
        original = pixels(lambda c: c.drawPath(phrase.path, WHITE))
        bend = mo.Polyline([(x - 350, y), (x, y - 32), (x + 350, y)])
        for group in (None, ["Cafe\u0301", "by the river"], [phrase.text]):
            with self.subTest(group=group):
                curve = g.TypeOnPath(phrase, groups=group)
                self.assertEqual(len(curve.parts), len(group or phrase.clusters))
                for i in range(2):
                    self.assertTrue(
                        np.array_equal(
                            pixels(
                                lambda c, curve=curve: c.drawPath(
                                    curve.at(straight), WHITE
                                )
                            ),
                            original,
                        )
                    )
                    self.assertFalse(
                        np.array_equal(
                            pixels(
                                lambda c, curve=curve: c.drawPath(curve.at(bend), WHITE)
                            ),
                            original,
                        )
                    )
                paths = curve.pieces(straight, 354, offset=-6)
                for ink, placed in paths:
                    self.assertTrue(
                        np.allclose(
                            ink.ink,
                            np.array(g._bounds(placed)) - [4, -6, 4, -6],
                            atol=0.0002,
                        )
                    )

    def test_straightened_phrase_matches_original_outlines(self):
        phrase = kt.title(self.font, "Ship on Friday.", size=122, tracking=-0.035)
        curve = g.TypeOnPath(phrase)
        x, y = phrase.anchor()
        xs = np.linspace(-286, 2440, 132)
        axis = mo.Polyline(np.c_[xs, np.full_like(xs, y)])
        at = np.interp(x, xs, axis.distances)
        pose = curve.at(axis, at)
        self.assertEqual(pose, phrase.path)
        pose.reset()
        self.assertEqual(curve.at(axis, at), phrase.path)
        self.assertNotEqual(curve.at(axis, at + 0.1), phrase.path)
        self.assertNotEqual(curve.at(axis, at, offset=0.1), phrase.path)
        self.assertNotEqual(curve.at(axis, at, scale=1.001), phrase.path)

    def test_fill_the_frame_from_inside_the_ink(self):
        for phrase in ("o", "i", "“", "W"):
            letter = self.title(phrase)
            area = lt.ink_window(letter.path)
            self.assertTrue(letter.path.contains(*area.center))
            self.assertAlmostEqual(area.width / area.height, 16 / 9)
            if phrase == "o":
                counter = letter.opening()
                self.assertFalse(letter.path.contains(*counter.center))

            def draw(c, area=area, letter=letter):
                factor = area.cover(804, 454)
                c.translate(400, 225)
                c.scale(factor, factor)
                c.translate(-area.center[0], -area.center[1])
                c.drawPath(letter.path, WHITE)

            self.assertEqual(pixels(draw).min(), 255)

    def test_flat_art_and_tall_frame(self):
        shape = sk.Path()
        shape.addRect(sk.Rect.MakeXYWH(701, -53, 180, 320))
        area = lt.ink_window(shape, aspect=9 / 16)
        self.assertAlmostEqual(area.width / area.height, 9 / 16)
        np.testing.assert_allclose(area.center, [791, 107], atol=1)
        # A two-sample inset on either side leaves 176 px of width.
        # At 9:16 the largest whole height is floor(176 * 16 / 9).
        self.assertEqual((area.width, area.height), (175.5, 312.0))

    def test_ink_window_excludes_holes_and_empty_shapes(self):
        shape = sk.Path()
        shape.addRect(sk.Rect.MakeLTRB(-50, -50, 50, 50))
        shape.addCircle(0, 0, 34)
        shape.setFillType(sk.PathFillType.kEvenOdd)
        area = lt.ink_window(shape, aspect=1, resolution=256)
        self.assertTrue(19 < area.width < 27)
        self.assertGreater(math.hypot(*area.center), 34)
        for kwargs in ({"aspect": 0}, {"resolution": 5}, {"resolution": 85.5}):
            with self.assertRaises(ValueError):
                lt.ink_window(shape, **kwargs)
        shape.toggleInverseFillType()
        with self.assertRaises(ValueError):
            lt.ink_window(shape)
        with self.assertRaises(ValueError):
            lt.ink_window(sk.Path())

    def test_curve_intervals_angles_and_repeat(self):
        phrase = self.title("Any route")
        curve = g.TypeOnPath(phrase)
        # A long descending vertical path. Positive offsets go screen left.
        vertical = mo.Polyline([(400, -125), (400, 575)])
        x_min, t, x_max, b = g._bounds(curve.at(vertical, offset=10, scale=0.8))
        self.assertAlmostEqual((x_min + x_max) / 2, 390, places=3)
        self.assertAlmostEqual((t + b) / 2, 225, places=3)
        self.assertAlmostEqual(b - t, 0.8 * curve.width, places=3)
        angles = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        ring = mo.Polyline(
            np.column_stack((400 + 130 * np.cos(angles), 225 + 130 * np.sin(angles))),
            closed=True,
        )
        a = curve.at(ring, -21)
        b = curve.at(ring, ring.length - 21)
        self.assertTrue(
            np.array_equal(
                pixels(lambda c: c.drawPath(a, WHITE)),
                pixels(lambda c: c.drawPath(b, WHITE)),
            )
        )
        for bad in ({"distance": -200}, {"scale": 0}, {"offset": math.inf}):
            with self.assertRaises(ValueError):
                curve.at(vertical, **bad)
        with self.assertRaises(ValueError):
            curve.at(ring, scale=ring.length / curve.width + 0.1)
        with self.assertRaises(ValueError):
            g.TypeOnPath(phrase, anchor=(0.5, 2))

    def test_type_enters_and_leaves_on_the_end_tangents(self):
        # Match an explicit extension, including size, heading and side offset.
        way = mo.Polyline([(140, 180), (340, 330), (600, 330)])
        long = mo.Polyline([(-660, -420), *way.points, (1600, 330)])
        distances = np.linspace(-500, way.length + 520, 60).reshape(6, 10)
        self.assertTrue(
            np.allclose(way.at(distances, extend=True), long.at(distances + 1000))
        )
        self.assertTrue(np.allclose(way.at(-50, extend=True), (100, 150)))
        self.assertTrue(
            np.allclose(
                way.pose(distances, 54, offset=3, extend=True),
                long.pose(distances + 1000, 54, offset=3),
            )
        )
        with self.assertRaises(ValueError):
            way.pose(distances, 54)
        text = g.TypeOnPath(self.title("All aboard"), groups=["All", "aboard"])
        with self.assertRaises(ValueError):
            text.at(way, 0)
        for t in (-159.0, -1.0, 0.0, 25.0, way.length, way.length + 205):
            a = text.at(way, t, scale=0.93, offset=-4, extend=True)
            b = text.at(long, t + 1000, scale=0.93, offset=-4)
            self.assertTrue(
                np.allclose(
                    [tuple(p) for p in a.getPoints(a.countPoints())],
                    [tuple(p) for p in b.getPoints(b.countPoints())],
                    atol=2e-4,
                )
            )
        loop = mo.Polyline([(0, 0), (12, 0), (12, 25)], closed=True)
        self.assertTrue(np.allclose(loop.at(1000), loop.at(1000, extend=True)))

    def test_follow_marks_short_and_long_lines(self):
        for text, groups, marks, span in [
            ("an edit", ["an edit"], [7], (100, 700)),
            ("one two", None, [-4, 33], (134, 552)),
            (
                "watch it run right past the edit",
                None,
                [0, 7, 18, 30, 31, 41, 51],
                (310, 490),
            ),
        ]:
            with self.subTest(text=text):
                line = self.title(text)
                phrase = kt.Phrase(line, groups)
                track = g.Follow(phrase, marks, span)
                for i, t in enumerate(marks):
                    pose = track.at(t)
                    np.testing.assert_allclose(pose.box, pose.groups[i].box, atol=1e-4)
                    self.assertGreaterEqual(pose.box[0], span[0] - 0.0001)
                    self.assertLessEqual(pose.box[2], span[1] + 0.0001)
                    self.assertEqual(pose.groups[i].remaining, 0)
                    self.assertEqual(sum(r.remaining == 0 for r in pose.groups), 1)
                    self.assertTrue(
                        pixels(
                            lambda c, pose=pose: pose.draw(
                                c, 0xFFFFFFFF, rest=0xFF333333, blur=2.0
                            )
                        ).any()
                    )
                    # Motion is continuous even at unsymmetrically spaced cuts.
                    dt = 0.00001
                    approx = (track.at(t + dt).dx - track.at(t - dt).dx) / (2 * dt)
                    self.assertAlmostEqual(approx, pose.speed, delta=0.01)
                self.assertEqual(track.at(-123).speed, 0)
                self.assertEqual(track.at(777).speed, 0)
                dx = np.array(
                    [track.at(i).dx for i in np.linspace(marks[0], marks[-1], 350)]
                )
                if line.ink[2] - line.ink[0] < span[1] - span[0]:
                    self.assertEqual(np.ptp(dx), 0.0)
                else:
                    self.assertLess(dx[-1], dx[0])
                    self.assertLessEqual(max(np.diff(dx)), 1e-6)
                    self.assertLess(track.at(marks[3]).speed, 0.0)
                self.assertEqual(track.at(marks[0]).box, track.at(-123).box)

    def test_holds_and_release(self):
        phrase = kt.Phrase(self.title("past the last cut"))
        marks = [10, 22, 38, 63]
        track = g.Follow(phrase, marks, (295, 505), holds=[4, 7, 6, 0])
        for i, t in enumerate((14, 29, 44, 80)):
            with self.subTest(t=t):
                a, b = track.at(marks[i]), track.at(t)
                self.assertEqual(a.dx, b.dx)
                self.assertEqual(a.speed, 0)
                self.assertEqual(b.speed, 0)
                np.testing.assert_allclose(a.box, b.box, atol=1e-5)
                self.assertEqual(b.groups[i].remaining, 0)
                if i < 3:
                    half = track.at((t + marks[i + 1]) / 2)
                    self.assertAlmostEqual(half.groups[i].remaining, 0.5)
                    self.assertAlmostEqual(half.groups[i + 1].remaining, 0.5)
        for holds in (
            [0],
            [],
            [4, -1, 0, 0],
            [12, 0, 0, 0],
            [0, 3, 26, 0],
            [0, 5, math.nan, 0],
            [1e-28, 0, 0, 0],
        ):
            with self.assertRaises(ValueError):
                g.Follow(phrase, marks, (180, 610), holds=holds)

    def test_follow_rejects_bad_marks_and_small_span(self):
        phrase = kt.Phrase(self.title("one two"))
        for marks, span in [
            ([1], (10, 620)),
            ([3, 3], (10, 620)),
            ([4, 3], (10, 620)),
            ([math.nan, 7], (10, 620)),
            ([0, 4], (0, 5)),
            ([0, 2], (41, 6)),
        ]:
            with self.assertRaises(ValueError):
                g.Follow(phrase, marks, span)


class Example(unittest.TestCase):
    def test_comparison_preserves_same_ink(self):
        study = gs.Study(example_font(None))

        def read(f):
            return study.image(f, 360).toarray(
                colorType=sk.ColorType.kRGBA_8888_ColorType
            )[:, :, :3]

        tone = np.array([(gs.BLUE >> k) & 255 for k in (16, 8, 0)])
        for f in (132, 181, 222):
            with self.subTest(f=f):
                rgb = read(f)
                actual = np.all(rgb == tone, axis=2)
                left, right = np.hsplit(actual, 2)
                self.assertGreater(left.sum(), 1200)
                self.assertLess(np.count_nonzero(left ^ right), 12)
        np.testing.assert_array_equal(read(132)[3, 5], read(222)[3, -5])
        self.assertTrue(np.all(read(289)[178:182, 68:572] == tone))
        np.testing.assert_array_equal(read(419), read(479))
        # Nonlinear seeking must not accumulate canvas transforms.
        first = read(109.375)
        read(260)
        np.testing.assert_array_equal(first, read(109.375))


class RegionalMotion(unittest.TestCase):
    def test_browser_data_keeps_source_names_out_of_markup(self):
        names = ["</script><img src=x>", '"__SEQUENCE__"', "one & two — 🪁"]
        record = [{"file": name} for name in names]
        html = study._sequence_page(record)
        self.assertNotIn(names[0], html)
        source = html.split('<script type="application/json" id="sources">')[1]
        self.assertEqual(json.loads(source.split("</script>", 1)[0]), record)

    def test_native_frames_and_different_area_sizes(self):
        zones = study._Zones((160, 90), (0.25, 0.4, 0.75, 0.6))
        blank = np.zeros((90, 160, 3), np.uint8)
        center = blank.copy()
        center[36:54, 40:80, 1] = 22
        center[36:54, 80:120, 0] = 21
        surround = np.full_like(center, 255)
        surround[36:54, 40:120] = center[36:54, 40:120]
        zones.add(None, blank, 41)
        zones.add(blank, center, 42)
        zones.add(center, surround, 43)
        zones.add(surround, surround, 44)
        self.assertEqual(zones.inside, [0.0, 0.5, 0.0, 0.0])
        self.assertEqual(zones.outside, [0.0, 0.0, 1.0, 0.0])
        self.assertEqual(zones.best["inside"][1], 42)
        self.assertEqual(zones.best["outside"][1], 43)
        inside = zones.best["inside"][2]
        self.assertTrue(np.array_equal(inside[:, :160], blank))
        self.assertTrue(np.array_equal(inside[:, -160:], center))
        self.assertEqual(inside[40, 164 + 41].tolist(), [77, 188, 255])

    def test_whole_frame_and_no_contrast(self):
        first = np.zeros((8, 8, 3), np.uint8)
        whole = study._Zones((8, 8), (0, 0, 1, 1))
        whole.add(None, first, 0)
        whole.add(first, 255 - first, 1)
        self.assertEqual(whole.inside, [0.0, 1.0])
        self.assertEqual(whole.outside, [None, None])
        self.assertEqual(whole.best, {})
        both = study._Zones((8, 8), (0.25, 0.25, 0.75, 0.75))
        both.add(first, 255 - first, 1)
        self.assertEqual(both.best, {})
        with self.assertRaises(ValueError):
            study._Zones((8, 8), (0.5, 0.5, 0.505, 0.7))


class Crossings(unittest.TestCase):
    def test_contacts_consider_the_ink_inside_each_named_path(self):
        def rect(x, y, X, Y):
            return sk.Path().addRect(sk.Rect.MakeLTRB(x, y, X, Y))

        hole = rect(-40, -40, 40, 40)
        hole.addRect(sk.Rect.MakeLTRB(-30, -30, 30, 30))
        hole.setFillType(sk.PathFillType.kEvenOdd)
        center = rect(-8, -8, 8, 8)
        labels = {"frame": hole, "center": center, "empty": sk.Path()}
        self.assertEqual(g.contacts(labels), [])
        self.assertEqual(g.contacts(labels, gap=22), [])
        self.assertEqual(g.contacts(labels, gap=23), [("frame", "center")])
        crossing = rect(7, 0, 100, 8)
        self.assertEqual(
            g.contacts({**labels, "route": crossing}),
            [("frame", "route"), ("center", "route")],
        )
        adjacent = rect(8, -2, 15, 2)
        self.assertEqual(g.contacts({"a": center, "b": adjacent}), [])
        self.assertEqual(g.contacts({"a": center, "b": adjacent}, gap=1), [("a", "b")])
        for bad in ({"gap": -1}, {"gap": 0.8}, {"threshold": 0}, {"threshold": 1.1}):
            with self.assertRaises(ValueError):
                g.contacts({}, **bad)
        hole.toggleInverseFillType()
        with self.assertRaises(ValueError):
            g.contacts(labels)

    def test_cropped_contacts_match_full_frame(self):
        from itertools import combinations

        paths = {
            i: sk.Path().addCircle(9.4 * i + 4, 22 + 15 * math.sin(1.7 * i), 11 + i % 4)
            for i in range(10)
        }
        coverage = {}
        for i, shape in paths.items():
            raw = pixels(lambda c, shape=shape: c.drawPath(shape, WHITE), (144, 78))[
                :, :, 0
            ]
            coverage[i] = raw.astype(np.float32) / 255
        for gap in (0, 2, 9):
            expected = [
                (i, j)
                for i, j in combinations(paths, 2)
                if kt.ink_contacts(coverage[i], coverage[j], gap=gap).any()
            ]
            self.assertEqual(g.contacts(paths, gap=gap), expected)

    def test_fractional_ink_at_the_edges_of_narrow_strips(self):
        for shape in [(2, 55), (11, 3), (6, 8), (1, 21)]:
            source = np.random.default_rng(116).uniform(0.28, 0.71, shape)
            for radius in (0.0, 0.3, 1.0, 1.8, 3.6, max(shape)):
                k = int(radius)
                kernel = np.array([radius - k] + [1.0] * (2 * k + 1) + [radius - k])
                kernel /= kernel.sum()
                h = source
                for axis in (0, 1, 0, 1):
                    h = np.apply_along_axis(
                        lambda row, k=k, kernel=kernel: np.convolve(
                            np.pad(row, k + 1, mode="edge"), kernel, "valid"
                        ),
                        axis,
                        h,
                    )
                expected = np.clip(0.5 + (h - 0.5) * (1 + 1.6 * radius), 0.0, 1.0)
                self.assertTrue(
                    np.allclose(g.bleed(source, radius), expected, atol=1e-10)
                )

    def test_expose_timing_coverage_and_crisp_holds(self):
        calls = []

        def moving(f):
            calls.append(f)
            return sk.Path().addRect(sk.Rect.MakeXYWH(17 + (f - 7) * 32, 10, 4, 3))

        frame = (48, 28)
        test = pixels(
            lambda c: g.expose(c, moving, 7, WHITE, shutter=0.5, samples=4), frame
        )
        self.assertEqual(len(calls), 4)
        self.assertEqual(sum(calls) / 4, 7)
        self.assertTrue(np.allclose(test[10:13, 11:27], 64, atol=1))
        self.assertEqual(np.count_nonzero(test[:, :, 0]), 3 * 16)
        calls.clear()
        pixels(
            lambda c: g.expose(c, moving, 7, WHITE, shutter=0.5, samples=5, cut=True),
            frame,
        )
        self.assertTrue(all(7 < t < 7.5 for t in calls))
        shape = sk.Path().addCircle(14.8, 11.6, 9.1)
        hold = pixels(lambda c: g.expose(c, lambda f: shape, 5, WHITE), frame)
        self.assertTrue(
            np.array_equal(hold, pixels(lambda c: c.drawPath(shape, WHITE), frame))
        )
        for bad in ({"samples": 2.5}, {"samples": 0}, {"shutter": 2}, {"density": 0}):
            with self.assertRaises(ValueError):
                pixels(lambda c, bad=bad: g.expose(c, moving, 3, WHITE, **bad), frame)

    def test_expose_preserves_opacity_clipping_and_reused_paths(self):
        shape = sk.Path()
        steps = []

        def slide(t):
            steps.append(t)
            shape.reset()
            return shape.addRect(sk.Rect.MakeXYWH(9 + (-2 if t < 1 else 2), 3, 4, 6))

        def draw(c):
            c.save()
            c.translate(3, -1)
            c.clipRect(sk.Rect.MakeLTRB(10, 0, 30, 21))
            g.expose(c, slide, 1, sk.Paint(Color=0x80FFFFFF), samples=2, density=2)
            c.restore()
            c.drawRect(sk.Rect.MakeLTRB(0, 10, 10, 14), WHITE)

        actual = pixels(draw, (40, 18))
        self.assertEqual(len(steps), 2)
        self.assertEqual(np.count_nonzero(actual[:8, :13]), 0)
        self.assertTrue(np.allclose(actual[3:7, 13:18], 64, atol=1))
        self.assertEqual(np.min(actual[10:14, :10]), 255)

    def test_ink_bleed(self):
        a = np.zeros((44, 80))
        a[4:38, 6:36] = a[4:38, 38:68] = 1
        a.flags.writeable = False
        result = g.bleed(a, 0)
        np.testing.assert_array_equal(a, result)
        self.assertFalse(np.shares_memory(a, result))
        b = g.bleed(a, 4)
        self.assertEqual(b[20, 36], 1)
        self.assertEqual(b[20, -1], 0)
        self.assertEqual(b.min(), 0.0)
        self.assertEqual(b.max(), 1.0)
        np.testing.assert_allclose(b, g.bleed(a.T, 4).T, atol=1e-12)
        for radius in (0.0, 0.5, 1.0, 3.0, 12.0):
            np.testing.assert_allclose(
                g.bleed(a, radius), g.bleed(a, radius + 1e-7), atol=1e-5
            )
        for radius in (-1, 81, math.nan, math.inf):
            with self.assertRaises(ValueError):
                g.bleed(a, radius)

    def test_paint_coverage(self):
        a = np.array([[0, 0.24, 1], [0.8, 0.7, 0.62]])
        for data in (a, a[::-1, ::-1], a[:, :1], a > 0.3):
            with self.subTest(shape=data.shape):
                rect = (2, 1, 2 + data.shape[1], 1 + data.shape[0])
                rgb = pixels(
                    lambda c, data=data, rect=rect: g.cover(c, data, WHITE, rect),
                    (9, 6),
                )
                target = np.zeros((6, 9))
                target[1 : rect[3], 2 : rect[2]] = data * 255
                np.testing.assert_allclose(rgb[:, :, 0], target, atol=1)
        for mask in ([], [[]], [[[0.42]]], [[-1]], [[2]], [[math.nan]], [["a"]]):
            with self.assertRaises(ValueError):
                pixels(lambda c, mask=mask: g.cover(c, mask, WHITE))
        for rect in ((0, 0, 1, 0), (0, 0, math.nan, 2)):
            with self.assertRaises(ValueError):
                pixels(lambda c, rect=rect: g.cover(c, a, WHITE, rect))

    def test_contact_and_coverage(self):
        for axis in ("x", "y"):
            for reverse in (True, False):
                for frame in ((192, 108), (108, 192)):
                    w, h = frame
                    cut = g.Wipe(
                        frame, [5, -12, 21, -2, 0], axis=axis, reverse=reverse, bleed=3
                    )
                    for relief in (0.0, 0.4, 1.0):
                        phase = cut.arrival(0.4 * w, 0.8 * h, relief=relief)
                        self.assertTrue(0 < phase < 1)
                        event = cut.at(phase, relief=relief)
                        self.assertAlmostEqual(event.distance(0.4 * w, 0.8 * h), 0.0)
                        self.assertAlmostEqual(
                            event.phase(0.4 * w, 0.8 * h, before=2, after=6), 0.25
                        )
                        for t in (0.0, 0.16, 0.64, 0.83, 1.0):
                            e = cut.at(t, relief=relief)
                            p = pixels(lambda c, e=e: e.paint(c, BLACK, WHITE), frame)
                            y, x = np.indices(p.shape[:2]) + 0.5
                            d = e.distance(x, y)
                            self.assertTrue((p[d > 2.5] == 255).all())
                            self.assertTrue((p[d < -2.5] == 0).all())
                            if t in (0.0, 1.0):
                                self.assertTrue((p == t * 255).all())

    def test_two_paints_and_no_clipping_leak(self):
        path = sk.Path().addRect(sk.Rect.MakeLTRB(60, 25, 140, 65))

        def draw(c):
            n = c.getSaveCount()
            g.Wipe((200, 90)).at(0.5).paint(
                c, WHITE, BLACK, path=path, before=BLACK, after=WHITE
            )
            self.assertEqual(n, c.getSaveCount())

        p = pixels(draw, (200, 90))[:, :, 0]
        np.testing.assert_array_equal(p[42, [20, 80, 120, 180]], [0, 255, 0, 255])
        np.testing.assert_array_equal(p[20, [20, 80, 120, 180]], [0, 0, 255, 255])

    def test_local_bend_preserves_counter_and_returns_to_real_curves(self):
        p = sk.Path().addCircle(100, 50, 30)
        p.addCircle(100, 50, 15)
        p.setFillType(sk.PathFillType.kEvenOdd)
        p.moveTo(20, 80).quadTo(60, 20, 120, 80).cubicTo(125, 100, 140, 85, 145, 80)
        flex = g.Flex(p, step=2)
        self.assertEqual(flex.closed, (True, True, False))
        wipe = g.Wipe((200, 100), bleed=40)
        for t in (0.0, 1.0):
            self.assertEqual(flex.pull(wipe.at(t), reach=30, shift=12), p)
        bent = flex.pull(wipe.at(0.5), reach=40, shift=16)
        self.assertEqual(bent.getFillType(), p.getFillType())
        self.assertTrue(bent.contains(116, 28))
        self.assertFalse(bent.contains(116, 48))
        self.assertFalse(bent.contains(20, 10))
        self.assertEqual(flex.map(lambda x, y: (x, y)), p)
        self.assertEqual(flex.pull(wipe.at(0.5), reach=40, shift=16), bent)
        # A compressed, originally straight closing edge must bend too.
        box = sk.Path().addRect(sk.Rect.MakeLTRB(20, 20, 180, 80))
        bend = g.Flex(box, step=2)
        up = g.Wipe((200, 100), axis="y", reverse=True)
        curve = bend.pull(up.at(0.5), reach=36, shift=15)
        self.assertAlmostEqual(curve.getBounds().left(), 20.0, places=3)
        self.assertTrue(curve.contains(100, 27))
        self.assertFalse(curve.contains(100, 92))

    def test_errors(self):
        cut = g.Wipe((200, 100))
        line = sk.Path().moveTo(0, 0).lineTo(100, 100)
        bend = g.Flex(line)
        for func in (
            lambda: g.Wipe((0, 90)),
            lambda: g.Wipe((23, 45), []),
            lambda: g.Wipe((20, 20), [0, math.nan]),
            lambda: cut.at(0.5, relief=2),
            lambda: cut.at(0.5).phase(0, 0, after=0),
            lambda: g.Flex(sk.Path()),
            lambda: bend.map(lambda x, y: (x, np.full_like(y, np.inf))),
            lambda: bend.pull(cut.at(0.5), reach=20, shift=15),
        ):
            with self.assertRaises(ValueError):
                func()


class BendTests(unittest.TestCase):
    def flat(self, knots, width=52.0):
        a = np.column_stack((350.0 * np.array(knots) - 150.0, np.zeros(len(knots))))
        return g.Ribbon(a, a + [0, width], knots=knots)

    def test_turn_over_and_seek(self):
        a = self.flat((0, 0.4, 1))
        b = g.Ribbon(-a.first, -a.second, knots=a.knots)
        transition = g.Bend(a, b, pivot=0.4)
        self.assertIs(transition.at(0), a)
        self.assertIs(transition.at(1), b)
        pose = transition.at(0.5, pin=(700, -13))
        self.assertTrue(np.allclose(pose.at(0.4, 0.5), [700, -13]))
        self.assertTrue(np.allclose(np.diff(pose.first[:, 0]), 0, atol=1.0e-6))
        self.assertTrue(
            np.allclose(np.linalg.norm(pose.first - pose.second, axis=1), 52)
        )
        self.assertAlmostEqual(abs(pose.first[-1, 1] - pose.first[0, 1]), 350)
        half = transition.at(0.5)
        other = g.Bend(a, b, pivot=0.4, turns=1).at(0.5)
        self.assertTrue(np.allclose(half.first, -other.first))
        self.assertTrue(np.array_equal(half.first, transition.at(0.5).first))

    def test_register_different_samples_and_material(self):
        a = self.flat((0, 0.35, 0.80, 1))
        x = np.linspace(0, 359, 78)
        y = 41 + np.sin(x / 102) * 93
        b = g.Ribbon(np.column_stack((x, y)), np.column_stack((x + 12, y + 94)))
        bend = g.Bend(a, b, pivot=0.404)
        for t in (0.0, 0.04, 0.27, 0.54, 0.88, 0.99, 1.0):
            p = bend.at(t, pin=(93.1, 25.33))
            self.assertTrue(np.allclose(p.at(0.404, 0.5), [93.1, 25.33]))
            self.assertFalse(p.band().isEmpty())
            self.assertFalse(p.first.flags.writeable)
            normal = bend.at(t)
            goal = (1 - t) * np.array(a.at(0.404, 0.5)) + t * np.array(b.at(0.404, 0.5))
            self.assertTrue(np.allclose(normal.at(0.404, 0.5), goal))
        v = np.linspace(0, 1, 234)
        self.assertTrue(
            np.allclose(bend.at(1 - 1.0e-7).at(v, 0.01), b.at(v, 0.01), atol=0.001)
        )
        self.assertTrue(
            np.allclose(bend.at(1.0e-7).at(v, 0.75), a.at(v, 0.75), atol=0.001)
        )

    def test_equivalent_stations(self):
        a = self.flat((0, 0.3, 0.7, 1))
        b = self.flat(np.linspace(0, 1, 11))
        both = g.Bend(a, b)
        self.assertEqual(len(both.knots), 11)
        self.assertTrue(np.allclose(both.at(0.5).first, b.first))

    def test_bound_the_inside_radius_when_asked(self):
        # The target has a tight turn. The source is too thick to make
        # that turn halfway through the change, well before it thins out.
        a = self.flat((0, 0.25, 0.5, 0.75, 1.0), 820.0)
        t = np.linspace(0, np.pi, 5)
        b = g.Ribbon(
            np.column_stack((74 * np.cos(t), 74 * np.sin(t))),
            np.column_stack((53 * np.cos(t), 53 * np.sin(t))),
        )
        bend = g.Bend(a, b)
        with self.assertRaises(ValueError):
            bend.at(0.5)
        for k in np.linspace(0, 1, 161):
            p = bend.at(k, narrow=True)
            self.assertGreater(np.min(np.linalg.norm(p.second - p.first, axis=1)), 0.0)
            self.assertTrue(np.isfinite(p.first).all())
            self.assertFalse(p.band().isEmpty())

    def test_footprint_and_limits(self):
        a = self.flat((0, 1))
        with self.assertRaises(ValueError):
            g.Bend(a, g.Ribbon(a.second, a.first))
        for kw in [{"pivot": 2}, {"pivot": np.nan}, {"turns": 0.25}]:
            with self.assertRaises(ValueError):
                g.Bend(a, a, **kw)
        b = g.Bend(a, a)
        for bad in (-1, 1.1, np.inf):
            with self.assertRaises(ValueError):
                b.at(bad)
        for bad in ([2], [1, 2, 3], [np.nan, 1]):
            with self.assertRaises(ValueError):
                b.at(0, pin=bad)


class RibbonTests(unittest.TestCase):
    def test_draw_up_to_the_same_nib(self):
        plate = sk.Surface(200, 36)
        plate.getCanvas().clear(0xFFFFFFFF)
        strip = g.Ribbon(
            [(4, 12), (104, 12), (204, 12)], [(4, 48), (104, 48), (204, 48)]
        )
        printed = strip.prepare(plate.makeImageSnapshot())

        def read(*a, **k):
            return pixels(lambda c: printed.draw(c, *a, **k), (208, 60))[30, 4:204, 0]

        final = read()
        self.assertTrue(np.all(final == 255))
        self.assertEqual(read(0.1, 0.1).max(), 0)
        self.assertEqual(read(opacity=0).max(), 0)
        self.assertTrue(np.allclose(read(opacity=0.5), 128, atol=1))
        crop = read(0.25, 0.75)
        self.assertTrue(np.all(crop[50:150] == 255))
        self.assertFalse(crop[:50].any() or crop[150:].any())
        ramp = read(0.25, 0.75, feather=0.05)
        self.assertTrue(np.all(np.diff(ramp[50:60].astype(float)) > 0))
        self.assertTrue(np.array_equal(ramp[60:140], crop[60:140]))
        self.assertTrue(np.allclose(ramp[140:150], ramp[59:49:-1], atol=2))
        self.assertTrue(np.array_equal(read(0.25, 0.75), crop))
        self.assertTrue(np.array_equal(read(), final))

    def test_crossing_replaces_the_whole_earlier_stroke(self):
        a = np.linspace(-np.pi / 2, 1.5 * np.pi, 271)
        xy = np.column_stack((180 + 128 * np.sin(a), 114 + 78 * np.sin(2 * a)))
        band = g.Ribbon.along(mo.Polyline(xy), 24)
        plate = sk.Surface(280, 56)
        c = plate.getCanvas()
        c.clear(0xFFFFFFFF)
        c.drawRect(sk.Rect.MakeLTRB(140, 0, 280, 56), sk.Paint(Color=0xFF606060))
        printed = band.prepare(plate.makeImageSnapshot(), divisions=7)

        def at(start, stop):
            return pixels(lambda c: printed.draw(c, start, stop), (360, 240))[
                108:120, 174:186, 0
            ]

        self.assertTrue(np.all(at(0, 0.52) == 255))
        self.assertTrue(np.all(at(0, 1) == 96))
        self.assertTrue(np.all(at(0.6, 1) == 96))
        self.assertTrue(np.all(at(0, 0.52) == 255))

    def test_texture_space_mask_and_limits(self):
        sheet = sk.Surface(100, 50)
        sheet.getCanvas().clear(0xFFFFFFFF)
        band = g.Ribbon([(20, 20), (220, 20)], [(20, 120), (220, 120)])
        printed = band.prepare(sheet.makeImageSnapshot())
        mask = sk.GradientShader.MakeLinear([(0, 0), (0, 50)], [0xFFFFFFFF, 0])
        v = pixels(lambda c: printed.draw(c, 0.1, 0.9, mask=mask), (240, 140))[:, :, 0]
        self.assertTrue(
            np.allclose(v[20:120, 80], 255 * (1 - (np.arange(100) + 0.5) / 100), atol=2)
        )
        self.assertFalse(v[:, 25].any())
        for kw in [
            {"start": 1, "stop": 0.1},
            {"start": -2},
            {"stop": 1.1},
            {"feather": np.nan},
            {"feather": -1},
            {"opacity": 2},
        ]:
            with self.assertRaises(ValueError):
                printed.draw(sheet.getCanvas(), **kw)

    def test_alignment_and_direction(self):
        edges = np.array([[16.0, 40.0], [144.0, 56.0], [500.0, 27.0]])
        strip = g.Ribbon(edges, edges + [0.0, 148.0], knots=[0.0, 0.1, 1.0])
        edges[:] = 0
        self.assertTrue(np.allclose(strip.at(0.1, 0.5), [144, 130]))
        u = np.array([[0, 0.1, 1], [0.1, 0, 0.1]])
        x, y = strip.at(u, np.array([[0.25], [0.75]]))
        self.assertEqual(x.shape, u.shape)
        self.assertTrue(np.allclose(y, [[77, 93, 64], [167, 151, 167]]))
        self.assertTrue(strip.band(0.5, 0.5).isEmpty())
        self.assertTrue(strip.band(top=0.3, bottom=0.3).isEmpty())
        center = strip.band(0.05, 0.6, top=0.25, bottom=0.75)
        self.assertTrue(center.contains(144, 130))
        self.assertFalse(center.contains(144, 65))
        self.assertFalse(center.contains(40, 130))
        backwards = g.Ribbon(strip.second, strip.first, knots=strip.knots)
        self.assertTrue(np.allclose(strip.at(0.74, 0.6), backwards.at(0.74, 0.4)))

    def test_along_and_across(self):
        v = mo.Polyline([(3, 5), (3, 80), (3, 305)])
        strip = g.Ribbon.along(v, [2, 4, 12])
        self.assertTrue(np.allclose(strip.knots, [0, 0.25, 1]))
        self.assertTrue(np.allclose(strip.at(0.25, 1), [1, 80]))
        self.assertTrue(np.allclose(strip.at(1, 0.5), [3, 305]))
        a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
        ring = mo.Polyline(
            np.column_stack((90 * np.cos(a), 90 * np.sin(a))), closed=True
        )
        band = g.Ribbon.along(ring, 36)
        self.assertTrue(band.band().contains(90, 0))
        self.assertFalse(band.band().contains(0, 0))
        self.assertTrue(np.allclose(band.at(0, 0.3), band.at(1, 0.3)))
        with self.assertRaises(ValueError):
            g.Ribbon.along(ring, np.linspace(20, 40, len(ring.distances)))
        with self.assertRaises(ValueError):
            g.Ribbon.along(ring, 195)  # Crosses the inside radius.

    def test_keep_flat_pixels_and_vector_holes(self):
        old = sk.Path().addCircle(120, 80, 56).addCircle(120, 80, 23)
        old.setFillType(sk.PathFillType.kEvenOdd)
        shape = g.Flex(old, step=1.5)
        plate = sk.Surface(240, 160)
        c = plate.getCanvas()
        c.clear(0)
        c.drawPath(old, WHITE)
        image = plate.makeImageSnapshot()
        flat = g.Ribbon([(0, 0), (240, 0)], [(0, 160), (240, 160)])
        a = pixels(lambda c: c.drawImage(image, 0, 0))
        b = pixels(lambda c: flat.draw(c, image))
        self.assertTrue(np.array_equal(a, b))
        self.assertEqual(flat.map(shape, (0, 0, 240, 160)), old)
        x = np.arange(60.0, 680.0, 5)
        y = 110 + 70 * np.sin(x / 110)
        strip = g.Ribbon(np.column_stack((x, y)), np.column_stack((x + 29, y + 132)))
        moved = strip.map(shape, (0, 0, 240, 160))
        self.assertFalse(moved.contains(*strip.at(0.5, 0.5)))
        self.assertTrue(moved.contains(*strip.at(0.67, 0.5)))
        vector = pixels(lambda c: c.drawPath(moved, WHITE))
        raster = pixels(lambda c: strip.draw(c, image))
        # Filtered source edges may be softer. The two images should register.
        area = np.count_nonzero((raster > 128) | (vector > 128))
        self.assertGreater(area, 12000)
        self.assertLess(np.count_nonzero((raster > 128) ^ (vector > 128)), 0.018 * area)

    def test_extend_the_image_to_the_smooth_boundary(self):
        plate = sk.Surface(96, 80)
        plate.getCanvas().clear(0xFFFFFFFF)
        image = plate.makeImageSnapshot()
        x = np.linspace(7.37, 351, 79)
        y = (x + 17) * 0.2 + 111 + 54 * np.sin(x * 0.021)
        strip = g.Ribbon.along(mo.Polyline(np.column_stack((x, y))), 58)
        a = pixels(lambda c: c.drawPath(strip.band(), WHITE), (360, 270))
        b = pixels(lambda c: strip.draw(c, image), (360, 270))
        self.assertLessEqual(np.abs(a.astype(int) - b).max(), 16)
        strip = g.Ribbon([(0, 0), (20, 0)], [(0, 1), (20, 1)])
        for kw in [
            {"divisions": -1},
            {"divisions": True},
            {"bleed": -1},
            {"divisions": 99999},
        ]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                strip.draw(plate.getCanvas(), image, **kw)

    def test_avoid_a_silent_local_fold(self):
        a = [(0, 2), (25, 2), (80, 3)]
        b = [(0, 6), (25, 5), (80, 7)]
        for bad in [
            b[:2],
            [b[0], b[2], b[1]],
            [b[0], a[1], b[2]],
            [b[0], (float("nan"), 9), b[2]],
            a,
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                g.Ribbon(a, bad)
        for k in [[0, 0, 1], [1, 0.5, 0], [1, 2, 3], [0, 1], [0, math.nan, 1]]:
            with self.assertRaises(ValueError):
                g.Ribbon(a, b, knots=k)
        with self.assertRaises(ValueError):
            g.Ribbon(a, b).at(0.4, 1.2)
        with self.assertRaises(ValueError):
            g.Ribbon(a, b).band(top=-1)


class RewriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font = example_font(None)

    def title(self, line, **kwargs):
        return kt.title(self.font, line, frame=(800, 450), size=56, **kwargs)

    def test_change_two_groups_with_shared_type(self):
        a = self.title("Turn rush into hush.")
        b = self.title("Turn a prompt into a film.", center=(0.54, 0.56))
        edit = g.Rewrite(a, b, ["Turn", "into", "."])
        self.assertEqual(len(edit.at(0.4)[1]), 2)
        for t, incoming, run in [(1, True, b), (0, False, a), (1, True, b)]:
            fixed, slots = edit.at(t)

            def draw(c, fixed=fixed, slots=slots, incoming=incoming):
                c.drawPath(fixed, WHITE)
                for slot in slots:
                    slot.draw(c, WHITE, incoming=incoming)

            x = pixels(draw)
            y = pixels(lambda c, run=run: c.drawPath(run.path, WHITE))
            self.assertLess(float(np.abs(x.astype(float) - y).mean()), 0.05)
        for p in (0.0, 0.1, 0.6, 0.9, 1.0):
            fixed, slots = edit.at(p)
            self.assertAlmostEqual(
                slots[1].baseline, a.baseline * (1 - p) + b.baseline * p
            )
            self.assertLess(slots[0].stop, slots[1].start)
            self.assertTrue(fixed.isFinite())
        with self.assertRaises(ValueError):
            slots = edit.at(0.01)[1]
            pixels(lambda c: slots[0].draw(c, WHITE, incoming=True))

    def test_first_last_and_empty_changes(self):
        a = self.title("right here")
        b = self.title("here and back")
        edit = g.Rewrite(a, b, "here")
        fixed, (first, last) = edit.at(0.4)
        self.assertTrue(first.new.isEmpty())
        self.assertTrue(last.old.isEmpty())

        def clipped(c):
            first.draw(c, WHITE, mask=(0, 450))
            last.draw(c, WHITE, incoming=True, mask=(0, 450))

        actual = pixels(clipped)
        x_min = int(first.stop) + 1
        x_max = int(last.start)
        self.assertGreater(x_max, x_min)
        self.assertFalse(actual[:, x_min:x_max].any())
        self.assertGreater(actual.sum(), 0)
        self.assertTrue(fixed.isFinite())

    def test_change_size_and_hold_two_counters(self):
        a = kt.title(self.font, "book", frame=(800, 450), size=110)
        b = kt.title(self.font, "look again", frame=(800, 450), size=55)
        slot = g.Rewrite(a, b, [("o", 0, 0), ("o", 1, 1)])
        for p in (0.0, 0.125, 0.5, 0.75, 0.875, 1.0):
            fixed, (first, last) = slot.at(p)
            box = fixed.computeTightBounds()
            h = first.old.computeTightBounds().height()
            self.assertAlmostEqual(
                h,
                a.select("b").path.computeTightBounds().height() * (1 - 0.5 * p),
                places=3,
            )
            self.assertAlmostEqual(box.left(), first.stop, places=3)
            self.assertAlmostEqual(box.right(), last.start, places=3)
            self.assertEqual(len(g.outlines(fixed)), 4)
            self.assertTrue(last.new.isFinite())
        self.assertAlmostEqual(
            last.new.computeTightBounds().right(), b.ink[2], places=3
        )

    def test_check_shared_ink(self):
        a = self.title("time after time")
        b = self.title("one more time")
        self.assertEqual(len(g.Rewrite(a, b, [("time", 1, 0)]).at(0.5)[1]), 1)
        for spec in ([], ["time", "time"], [("time", 0, -1)], [("after", 1, 1)]):
            with self.assertRaises(ValueError):
                g.Rewrite(a, b, spec)
        with self.assertRaises(ValueError):
            g.Rewrite(self.title("in or out"), self.title("out or in"), ["in", "out"])


class Visibility(unittest.TestCase):
    def test_partial_and_multiple_occluders(self):
        def patch(x_min, x_max):
            return sk.Path().addRect(sk.Rect.MakeLTRB(x_min, 0, x_max, 20))

        ink = patch(10, 110)
        self.assertEqual(g.visibility(ink, ()), 1.0)
        self.assertEqual(g.visibility(ink, patch(66, 275)), 0.56)
        self.assertEqual(
            g.visibility(ink, [patch(-20, 25), patch(20, 40), patch(80, 140)]), 0.4
        )
        self.assertEqual(g.visibility(ink, ink), 0.0)
        self.assertEqual(g.visibility(ink, patch(-30, -20)), 1.0)
        self.assertEqual(g.visibility(ink, [patch(8, 50), patch(9, 35)]), 0.6)
        self.assertEqual(tuple(ink.computeTightBounds()), (10, 0, 110, 20))

    def test_hole_and_fractional_occlusion(self):
        ink = sk.Path().addRect(sk.Rect.MakeLTRB(-120, -40, 40, 120))
        cover = sk.Path(ink).addRect(sk.Rect.MakeLTRB(-99, -20, 21, 80))
        cover.setFillType(sk.PathFillType.kEvenOdd)
        self.assertAlmostEqual(g.visibility(ink, cover), 120 * 100 / (160**2), places=6)
        edge = sk.Path().addRect(sk.Rect.MakeLTRB(-12.4, -45, 60, 150))
        self.assertAlmostEqual(g.visibility(ink, edge), 107.6 / 160, places=3)
        for bad in [sk.Path(), sk.Path().moveTo(30, 40).lineTo(0, 0)]:
            with self.assertRaises(ValueError):
                g.visibility(bad, ())
        inv = sk.Path(cover)
        inv.toggleInverseFillType()
        with self.assertRaises(ValueError):
            g.visibility(ink, inv)


class InkMaterial(unittest.TestCase):
    def test_bridge_adds_ink_only_at_contact(self):
        top = np.zeros((96, 95), dtype=bool)
        top[12:22, 75] = True
        top[17:49, 21:38] = True
        bottom = np.zeros_like(top)
        bottom[51:, :] = True
        baseline = top | bottom
        result = g.bridge(top, bottom, 9)
        self.assertTrue(np.all(result >= baseline))
        self.assertLessEqual(result.max(), 1)
        self.assertGreater(result[49, 29], 0.9)
        np.testing.assert_array_equal(result[:29], baseline[:29])
        np.testing.assert_array_equal(result[:, 60:], baseline[:, 60:])
        np.testing.assert_array_equal(result, g.bridge(bottom, top, 9))
        np.testing.assert_array_equal(g.bridge(top, bottom, 0), baseline)
        np.testing.assert_allclose(g.bridge(top.T, bottom.T, 9).T, result, atol=1e-10)
        np.testing.assert_allclose(g.bridge(top, bottom, 9.0000001), result, atol=1e-6)

    def test_bridge_keeps_coverage_and_validates_planes(self):
        thin = np.eye(25, dtype="f") * 0.67
        empty = np.zeros_like(thin)
        self.assertLess(g.bleed(thin, 5).max(), 0.01)
        for mask in (empty, thin, thin / 2):
            np.testing.assert_array_equal(g.bridge(thin, mask, 5), thin)
        for mask in (
            empty[:, 4:],
            thin * 2,
            empty[None, :, :],
            np.full_like(thin, np.nan),
        ):
            with self.assertRaises(ValueError):
                g.bridge(mask, thin, 2)
        for r in (-0.1, 26, math.inf):
            with self.assertRaises(ValueError):
                g.bridge(thin, thin, r)

    def test_ink_proof_on_the_actual_face(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as output:
            case = Path(output) / "sub" / "Ink.png"
            font = example_font(None)
            gs.ink_sheet(font, "merge", case)
            image = sk.Image.MakeFromEncoded(sk.Data.MakeFromFileName(str(case)))
            self.assertGreater(image.width(), 1200)
            self.assertGreater(image.height(), 600)
            with self.assertRaises(FileExistsError):
                gs.ink_sheet(font, "merge", case)
            for args in (
                {"size": math.nan},
                {"size": 0},
                {"radii": (1, 2)},
                {"radii": (1, 8, 99)},
            ):
                with self.assertRaises(ValueError):
                    gs.ink_sheet(font, "ink", case, **args)
            with self.assertRaises(ValueError):
                gs.ink_sheet(font, "a very very long sentence that cannot fit", case)

    def test_wake_tracks_the_actual_edge(self):
        a = np.zeros((4, 8), "f")
        a[0, 3] = 1
        a[1, 1] = 0.25
        a[1, 4] = 0.65
        a[2, 0] = 1
        a[3, -1] = 0.8
        self.assertTrue(np.array_equal(a, fx.wake(a, 0.0)))
        out = fx.wake(a, [3, 5, 0, 1])
        self.assertAlmostEqual(out[0, 0], np.exp(-1.0), places=6)
        self.assertGreaterEqual(out[1, 1], a[1, 1])
        self.assertLess(out[1, 1], a[1, 4])
        self.assertTrue(np.array_equal(out[0, 3:], a[0, 3:]))
        self.assertTrue(np.array_equal(out[2], a[2]))
        flipped = fx.wake(a[:, ::-1], [3, 5, 0, 1], direction=-1)
        self.assertTrue(np.array_equal(out, flipped[:, ::-1]))
        self.assertTrue(np.array_equal(out.T, fx.wake(a.T, [3, 5, 0, 1], axis="y")))
        self.assertTrue(np.array_equal(a[:, :1], fx.wake(a[:, :1], 10.0)))
        self.assertEqual(fx.wake([[0.7]], 2).shape, (1, 1))
        for bad in (-1, float("inf"), [1, 2]):
            with self.assertRaises(ValueError):
                fx.wake(a, bad)

    def test_grains_belong_to_visible_ink(self):
        m = np.zeros((10, 20), "f")
        m[4, 8], m[9, 15] = 0.2, 0.8
        pts = fx.ink_points(m, 1000, seed=5)
        self.assertTrue(np.array_equal(pts, fx.ink_points(m, 1000, seed=5)))
        self.assertFalse(np.array_equal(pts, fx.ink_points(m, 1000, seed=6)))
        x, y = np.rint(pts).astype(int).T
        self.assertTrue((m[y, x] > 0).all())
        self.assertEqual(np.count_nonzero(x == 8), 200)
        for mask in (np.zeros_like(m), m.reshape(-1), np.array([[1.1]])):
            with self.assertRaises(ValueError):
                fx.ink_points(mask, 10)

    def test_fractional_deposit_and_evaporation(self):
        field = fx.deposit(
            [[1.25, 2.50], [1.0, 2.0], [1.0e12, 0]], (5, 6), weight=[2.0, 0.8, 1.0]
        )
        self.assertAlmostEqual(float(field.sum()), 2.8, places=5)
        self.assertAlmostEqual(float(field[2, 1]), 1.55)
        self.assertAlmostEqual(float(field[3, 2]), 0.25)
        self.assertEqual(fx.deposit(np.zeros((0, 2)), (4, 3)).sum(), 0.0)
        x = fx.deposit([[-0.75, 0.50], [1.50, 1]], (2, 2))
        np.testing.assert_array_equal(x, [[0.125, 0.0], [0.125, 0.5]])
        with self.assertRaises(ValueError):
            fx.deposit([[1.0, 1.0]], (4, 3), weight=-1)
        with self.assertRaises(ValueError):
            fx.deposit([[np.nan, 1.0]], (2, 3))


class MatchedShapes(unittest.TestCase):
    def setUp(self):
        self.a = sk.Path().addRect(sk.Rect.MakeLTRB(12, 20, 72, 152))
        # Opposite winding and a different seam.
        self.b = sk.Path().addPoly([(240, 40), (160, 40), (160, 90), (240, 90)], True)
        self.pairs = [
            ((72, 152), (240, 90)),
            ((12, 20), (160, 40)),
            ((12, 152), (160, 90)),
            ((72, 20), (240, 40)),
        ]

    def test_keeps_corners_and_original_ends(self):
        a, b = self.a, self.b
        x = g.Morph(a, b, self.pairs)
        self.assertEqual(x.at(0), a)
        self.assertEqual(x.at(1.0), b)
        self.assertTrue(
            np.allclose(tuple(x.at(0.5).computeTightBounds()), [86, 30, 156, 121])
        )
        self.assertEqual(x.at(0.5), x.at(0.5))
        self.assertTrue(
            np.allclose(
                x.pair.start[list(x.pair.pins)],
                [[12, 20], [72, 20], [72, 152], [12, 152]],
            )
        )
        a.reset()
        self.assertFalse(x.at(0).isEmpty())
        self.assertTrue(x.at(x.pair.arc()).isFinite())
        self.assertEqual(x.at(np.ones(len(x.pair.start))), b)
        with self.assertRaises(ValueError):
            x.at(1.001)

    def test_single_pen_stroke_around_a_hole(self):
        # The path doubles back on its way from the outer to the inner loop.
        path = sk.Path().addPoly(
            [
                (8, 8),
                (98, 8),
                (98, 90),
                (8, 90),
                (8, 8),
                (28, 28),
                (28, 70),
                (78, 70),
                (78, 28),
                (28, 28),
            ],
            True,
        )
        self.assertEqual(len(g.outlines(path)), 1)
        parts = g.outlines(path, resolve=True)
        self.assertEqual(len(parts), 2)
        rebuilt = sk.Path()
        rebuilt.setFillType(sk.PathFillType.kEvenOdd)
        for part in parts:
            rebuilt.addPath(part)
        self.assertFalse(rebuilt.contains(36, 34))
        self.assertTrue(rebuilt.contains(14, 14))
        self.assertTrue(sk.Op(path, rebuilt, sk.PathOp.kXOR_PathOp).isEmpty())

    def test_resolved_outlines_follow_the_fill(self):
        pair = sk.Path().addRect(sk.Rect.MakeXYWH(0, 0, 30, 50))
        pair.addRect(sk.Rect.MakeXYWH(16, 5, 37, 60))
        self.assertEqual(len(g.outlines(pair)), 2)
        self.assertEqual(len(g.outlines(pair, resolve=True)), 1)
        empty = sk.Path(pair).addPath(pair)
        empty.setFillType(sk.PathFillType.kEvenOdd)
        with self.assertRaises(ValueError):
            g.outlines(empty, resolve=True)
        with self.assertRaises(ValueError):
            g.outlines(sk.Path().moveTo(0, 2).lineTo(0, 3).lineTo(9, 3), resolve=True)

    def test_curves_and_ledges(self):
        a = sk.Path().addCircle(150, 100, 60)
        b = sk.Path().moveTo(380, 100).cubicTo(360, 20, 255, 0, 260, 100)
        b.cubicTo(250, 168, 390, 180, 380, 100).close()
        x = g.Morph(a, b, [((210, 100), (380, 100)), ((90, 100), (260, 100))])
        self.assertEqual(x.at(0), a)
        self.assertEqual(x.at(1), b)
        self.assertTrue(x.at(0.5).contains(240, 100))

    def test_never_guesses_topology_or_distant_points(self):
        bad = sk.Path(self.a).addRect(sk.Rect.MakeLTRB(24, 47, 35, 83))
        opened = sk.Path().moveTo(12, 20).lineTo(72, 20).lineTo(35, 83)
        for first in (bad, opened, sk.Path()):
            with self.assertRaises(ValueError):
                g.Morph(first, self.b, self.pairs)
        for pairs in (
            [],
            self.pairs * 2,
            [((50, 100), (160, 40))],
            [((np.nan, 100), (1, 2))],
            [[1, 2, 3]],
        ):
            with self.assertRaises(ValueError):
                g.Morph(self.a, self.b, pairs)

    def test_outlines_keep_curves_and_endpoints(self):
        a = sk.Path().addCircle(200, 80, 31)
        b = sk.Path().moveTo(14, 32).lineTo(0, 0).quadTo(33, 8, 90, 90)
        b.cubicTo(45, 76, 45, 65, 21, 80).close()
        both = sk.Path(a).addPath(b)
        x, y = g.outlines(both)
        self.assertEqual(x, a)
        self.assertEqual(y, b)
        x.reset()
        self.assertEqual(g.outlines(both)[0], a)
        for bad in (sk.Path(), sk.Path(b).lineTo(1, 2), sk.Path().moveTo(3, 3).close()):
            with self.assertRaises(ValueError):
                g.outlines(bad)

    def test_match_rounded_counters(self):
        start = sk.Path().addCircle(100, 100, 80).addCircle(100, 100, 42)
        stop = sk.Path().addOval(
            sk.Rect.MakeLTRB(240, 40, 360, 160), sk.PathDirection.kCCW
        )
        stop.addOval(sk.Rect.MakeLTRB(270, 52, 330, 148))
        rings = [
            g.Morph(a, b, pairs="extrema")
            for a, b in zip(g.outlines(start), g.outlines(stop))
        ]
        for phase in np.linspace(0, 1, 17):
            field = sk.Path()
            field.setFillType(sk.PathFillType.kEvenOdd)
            for m in rings:
                field.addPath(m.at(phase))
            x = 100 + 200 * phase
            self.assertTrue(field.contains(x + 54, 100))
            self.assertFalse(field.contains(x, 100))
            self.assertFalse(field.contains(x + 85, 100))
        with self.assertRaises(ValueError):
            g.Morph(
                sk.Path().addPoly([(0, 0), (3, 10), (10, 7)], True), self.b, "extrema"
            )


class Traces(unittest.TestCase):
    def test_open_line_keeps_all_corners_and_anchors(self):
        a = [(1, 1), (12, 1), (13, 8), (20, 1)]
        b = [(2, 1), (3, 5), (5, 1), (11, 5), (14, 2), (25, 2)]
        pair = mo.stroke_pair(a, b, [(1, 2), (2, 4)], spacing=2)
        self.assertFalse(pair.closed)
        self.assertEqual(len(pair.pins), 4)
        self.assertEqual((pair.arc()[0], pair.arc()[-1]), (0, 1))
        self.assertTrue(np.all(np.diff(pair.arc()) > 0))
        for curve, points, indices in [
            (pair.start, a, [0, 1, 2, 3]),
            (pair.stop, b, [0, 2, 4, 5]),
        ]:
            for vertex in points:
                self.assertTrue(np.any((curve == vertex).all(axis=1)))
            np.testing.assert_array_equal(
                curve[list(pair.pins)], np.array(points)[indices]
            )
            self.assertLessEqual(
                np.linalg.norm(np.diff(curve, axis=0), axis=1).max(), 2.000001
            )
        phase = mo.sweep(0.6, pair.arc() + 0.2, 0.4)
        first, last = pair.at(phase)[[0, -1]]
        np.testing.assert_array_equal(first, b[0])
        np.testing.assert_array_equal(last, a[-1])
        np.testing.assert_array_equal(pair.at(0), pair.start)
        np.testing.assert_array_equal(pair.at(1), pair.stop)

    def test_single_line_made_from_opposite_winding_and_open_loop(self):
        points = [(2, 6), (0, 2), (1, 0), (2, 2), (2, 6)]
        slash = [(5, 2), (5, 9)]
        p = mo.stroke_pair(points, slash)
        np.testing.assert_allclose(p.start, points)
        self.assertEqual(p.pins, (0, 4))
        np.testing.assert_allclose(p.stop[:, 1], 2 + 7 * p.arc())
        self.assertEqual(p.arc()[-1], 1)
        full = mo.contour(points, points[::-1])
        self.assertTrue(full.closed)
        self.assertLess(full.arc()[-1], 1)

    def test_invalid_stroke_marks(self):
        line = [(10, 5), (1, 2), (30, 7), (0, 1)]
        for pins in [
            [(3, 1)],
            [(1, 1), (2, 1)],
            [(2, 1), (1, 2)],
            [(1, 2), (2, 1)],
            [(0, 0)],
            [(1, 1.5)],
            [(2, 8)],
            [(1,)],
        ]:
            with self.subTest(pins=pins), self.assertRaises(ValueError):
                mo.stroke_pair(line, line, pins)
        with self.assertRaises(ValueError):
            mo.stroke_pair(line, line, spacing=np.nan)
        with self.assertRaises(ValueError):
            mo.stroke_pair(line, [(1, 1), (1, 1)])

    def test_distance_includes_every_corner_once(self):
        pen = mo.Polyline([(0, 0), (20, 0), (20, 10), (50, 10)])
        np.testing.assert_array_equal(
            pen.segment(1, 35), [[1, 0], [20, 0], [20, 10], [25, 10]]
        )
        np.testing.assert_array_equal(pen.segment(30, 20), [[20, 10], [20, 0]])
        np.testing.assert_array_equal(pen.segment(20, 20), [[20, 0]])
        np.testing.assert_array_equal(pen.segment(60, 0), pen.points[::-1])
        np.testing.assert_array_equal(
            pen.segment(58, 72, extend=True), [[48, 10], [50, 10], [62, 10]]
        )
        with self.assertRaises(ValueError):
            pen.segment(-1, 4)
        with self.assertRaises(ValueError):
            pen.segment(np.nan, 4)

    def test_cross_the_seam(self):
        loop = mo.Polyline([(0, 0), (7, 0), (7, 3), (0, 3)], closed=True)
        a = [[0, 2], [0, 0], [7, 0], [7, 2]]
        np.testing.assert_array_equal(loop.segment(18, 29), a)
        np.testing.assert_array_equal(loop.segment(9, -2), a[::-1])
        np.testing.assert_array_equal(loop.segment(20, 40), loop.points)
        np.testing.assert_array_equal(loop.segment(-3, 0), [[0, 3], [0, 0]])
        with self.assertRaises(ValueError):
            loop.segment(0, 21)


if __name__ == "__main__":
    unittest.main()
