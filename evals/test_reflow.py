"""Motion layout, correspondence, protection and subframe collision checks."""

import sys
import unittest
from itertools import permutations

import numpy as np
from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import reflow
finally:
    sys.path.pop(0)


class Fields(unittest.TestCase):
    def test_sites_fit_shape_and_clear_each_other(self):
        shape = np.ones((100, 145))
        shape[10:74, 73:90] = 0
        shape[20:35, :25] = 0.49
        r = 2 + np.arange(30) % 6
        origin = 17.0, -129.0
        points = reflow.sites(shape, len(r), radius=r, gap=3.1, seed=13, origin=origin)
        self.assertEqual(points.shape, (len(r), 2))
        self.assertFalse(reflow.encounters(points, points, r, gap=3))
        p = points - origin
        q = reflow.sites(shape, len(r), radius=r, gap=3.1, seed=13)
        np.testing.assert_array_equal(p, q)
        self.assertTrue(((p - r[:, None]) > 0).all())
        self.assertTrue(((p + r[:, None]) < (145, 100)).all())
        for loc, radius in zip(p, r):
            blocked = np.argwhere(shape < 0.5)[:, ::-1] + 0.5
            self.assertGreater(np.hypot(*(blocked - loc).T).min(), radius + 0.70)

    def test_exact_capacity_and_small_mask(self):
        points = reflow.sites(np.ones((4, 3)), 12)
        self.assertEqual(len(np.unique(points, axis=0)), 12)
        np.testing.assert_array_equal(reflow.sites([[0.5]], 1), [[0.5, 0.5]])
        self.assertFalse(reflow.encounters([[5, 1]], [[3, 4]], 4))

    def test_assignment_keeps_promises(self):
        a = np.array([[8, 6], [3, 0], [5, 4], [6, 7], [4, 2]], dtype=float)
        b = a[[1, 4, 0, 3, 2]] + [0.1, 0.1]
        np.testing.assert_array_equal(reflow.assign(a, b), [2, 0, 4, 3, 1])
        pins = [(4, 3), (1, 4)]
        out = reflow.assign(a, b, pins=pins)
        self.assertTrue(all(out[i] == j for i, j in pins))
        np.testing.assert_array_equal(np.sort(out), np.arange(len(a)))

        def cost(q):
            return ((a - b[list(q)]) ** 2).sum()

        best = min(
            cost(p)
            for p in permutations(range(len(a)))
            if all(p[i] == j for i, j in pins)
        )
        self.assertAlmostEqual(cost(out), best)
        frozen = list(enumerate([3, 4, 1, 0, 2]))
        np.testing.assert_array_equal(reflow.assign(a, b, pins=frozen), [3, 4, 1, 0, 2])

    def test_swept_encounters(self):
        # Both shutter ends look clear. Inside the frame, two icons trade positions.
        a = np.array([[0, 0], [8, 1], [9, 0]])
        b = np.array([[9, 0], [8, 1], [0, 0]])
        contact = reflow.encounters(a, b, [0.5, 0.25, 0.75])
        self.assertEqual(len(contact), 2)
        self.assertEqual(contact[0], reflow.Encounter((0, 2), 0.5, -1.25))
        self.assertEqual(contact[1].pair, (1, 2))
        self.assertAlmostEqual(contact[1].phase, 1 / 9)
        self.assertAlmostEqual(contact[1].clearance, 0.0)
        x = reflow.encounters(a, b, [0.5, 0.25, 0.75], gap=0.25)
        self.assertEqual(x[0].pair, (0, 1))
        self.assertAlmostEqual(x[0].phase, 8 / 9)
        self.assertAlmostEqual(x[0].clearance, 0.25)
        self.assertEqual(
            reflow.encounters(a, a, 0, gap=2), [reflow.Encounter((1, 2), 0.0, 2**0.5)]
        )

    def test_swept_encounter_at_fractional_gap(self):
        a = [[0, 0], [-5, 20.1]]
        b = [[0, 0], [5, 20.1]]
        self.assertFalse(reflow.encounters(a, b, 10, gap=0.099))
        hits = reflow.encounters(a, b, 10, gap=0.1)
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit.pair, (0, 1))
        self.assertEqual(hit.phase, 0.5)
        self.assertAlmostEqual(hit.clearance, 0.1)

    def test_route_uses_distance_and_supports_holds(self):
        a = np.array([[2.0, 8.0], [1.0, 2.0], [2.0, 6.0], [0.0, 1.0]])
        b = np.array([[8.0, 8.0], [2.0, 2.0], [8.0, 6.0], [0.0, 1.0]])
        route = reflow.Routes(a, b, protect=(3, 5, 7, 7), rounding=0)
        np.testing.assert_array_equal(route.at(-0.5), a)
        np.testing.assert_array_equal(route.at(2), b)
        np.testing.assert_allclose(
            route.at([0.5, 1, 0.5, 0.5]), [[5, 8], [2, 2], [5, 5], [0, 1]]
        )
        self.assertAlmostEqual(route.length[2], 4 + 2 * 2**0.5)
        self.assertEqual(route.length[-1], 0)
        self.assertEqual(route.length[0], 6)
        np.testing.assert_allclose(
            route.at([0.25, 0.25, 2**0.5 / route.length[2], 0.25])[2], [3, 5]
        )
        a[:] = b[:] = 0
        self.assertAlmostEqual(route.at(0.5)[0, 0], 5.0)
        with self.assertRaises(ValueError):
            route.length[0] = 0

    def test_many_directions_with_a_protected_line(self):
        rng = np.random.default_rng(42)
        xy = rng.uniform((-10, -8), (10, 8), (480, 2))
        far = (abs(xy) > [4.4, 2.4]).any(axis=1)
        a, b = xy[far], xy[far][::-1].copy()
        pad = np.linspace(0, 1.4, len(a))
        round_off = rng.uniform(0.0, 2.0, len(a))
        route = reflow.Routes(a, b, protect=(-3, -1, 3, 1), pad=pad, rounding=round_off)
        np.testing.assert_allclose(route.at(0), a)
        np.testing.assert_allclose(route.at(1), b)
        previous = a
        for t in np.linspace(0, 1, 402)[1:]:
            p = route.at(t)
            self.assertTrue((abs(p) - [3, 1] - pad[:, None]).max(axis=1).min() > -1e-10)
            dist = np.hypot(*(p - previous).T)
            self.assertTrue((dist <= route.length / 401 + 1e-9).all())
            previous = p

    def test_exact_corner_or_edge(self):
        start = [[0, 0], [10, 10], [0, 4], [0, 10]]
        stop = [[10, 10], [3, 0], [10, 4], [10, 10]]
        straight = reflow.Routes(start, stop)
        np.testing.assert_allclose(
            straight.at(0.6), 0.4 * np.array(start) + 0.6 * np.array(stop)
        )
        go = reflow.Routes(start, stop, protect=[0, 0, 10, 10], rounding=48)
        self.assertEqual(go.length[3], 10)
        self.assertEqual(go.length[0], 20)
        xy = go.at(0.5)
        self.assertTrue((np.isin(xy, [0, 10])).any(axis=1).all())

    def test_pairs_across_strips(self):
        layout = np.column_stack((np.arange(623) * 4.0, np.ones(623)))
        stop = layout.copy()
        stop[0], stop[-1] = layout[-1], layout[0]
        hits = reflow.encounters(layout, stop, 0.0, gap=1.0e-9)
        self.assertEqual(len(hits), 2 * 621 + 1)
        self.assertEqual(sum(m.pair == (0, 622) for m in hits), 1)
        self.assertEqual(hits[-1].pair, (621, 622))

    def test_bad_arguments(self):
        a = [[0, 0], [500, 0]]
        for op in (
            lambda: reflow.sites([1], 2),
            lambda: reflow.sites([[np.nan]], 1),
            lambda: reflow.sites([[2.0]], 1),
            lambda: reflow.sites([[1]], 0),
            lambda: reflow.sites([[0]], 1),
            lambda: reflow.sites([[1]], 1, origin=[1]),
            lambda: reflow.sites(np.ones((10, 10)), 5, radius=4),
            lambda: reflow.sites(np.ones((10, 10)), 5, radius=-1),
            lambda: reflow.assign(a, a, pins=[(0, 0), (1, 0)]),
            lambda: reflow.assign(a, a, pins=[(2, 0)]),
            lambda: reflow.assign(np.zeros((5000, 2)), np.zeros((5000, 2))),
            lambda: reflow.assign(a, a, pins=[(0, 1), (0, 0)]),
            lambda: reflow.Routes(a, a, protect=(1, -5, 4, 10), pad=5),
            lambda: reflow.Routes(a, a, protect=(1, 3, 4, 1)),
            lambda: reflow.Routes(a, a, pad=[1, 2, 3]),
            lambda: reflow.Routes([], []),
            lambda: reflow.Routes(a, [a[0]]),
            lambda: reflow.Routes([[np.nan, 1]], [[2, 1]]),
            lambda: reflow.Routes(a, a).at([0, np.nan]),
            lambda: reflow.encounters(a, a, 2, gap=-1),
        ):
            with self.subTest(case=op), self.assertRaises(ValueError):
                op()


if __name__ == "__main__":
    unittest.main()
