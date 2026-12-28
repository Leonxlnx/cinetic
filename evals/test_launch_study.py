"""Follow the same evidence from a question to a task in the launch study."""

import sys
import unittest

import numpy as np
import skia as sk
from studio import SKILL, example_font

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import graphic as g
    import launch_study as launch
finally:
    sys.path.pop(0)


def render(scene, frame, height=360):
    screen = sk.Surface(height * 16 // 9, height)
    c = screen.getCanvas()
    c.scale(height / 1080, height / 1080)
    scene(c, frame)
    return g.rgb(screen.makeImageSnapshot())


class ConversationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.film = launch.Study(example_font(None))

    def test_decision_survives_the_exchange(self):
        s = self.film
        for frame in (91.5, 105, 117, 129.5, 143):
            band, _, line, _ = next(s.reply(frame, decision_only=True))
            self.assertFalse(line.isEmpty())
            self.assertTrue(
                sk.Op(line, band, sk.PathOp.kDifference_PathOp).isEmpty(), frame
            )
        self.assertEqual(s.decision.source.text, s.decision.target.text)
        self.assertEqual(s.decision.target.text, "Ship on Friday.")

    def test_matching_join_on_the_decision_and_the_checkbox(self):
        s = self.film
        for height in (180, 540):
            for f, left, right in ((154, s.opening, s.cite), (625, s.task, s.close)):
                diff = g.seam(render(left, f, height), render(right, f, height))
                self.assertEqual(diff["changed"], 0, (height, f, diff))

    def test_overpass_avoids_the_name_and_the_assignment(self):
        s = self.film
        for frame in (416, 428.25, 441, 454.5, 469, 482, 501, 512, 525.75, 537, 556):
            me, job, (x, y, r) = s.transfer(frame)
            face = sk.Path().addCircle(x, y, r)
            self.assertFalse(
                g.contacts({"task": job[2], "assignee": me[2], "avatar": face}), frame
            )
            self.assertEqual(g.visibility(me[2], job[0]), 1, frame)
            self.assertEqual(g.visibility(job[2], me[0]), 1, frame)
        self.assertLess(s.name.anchor()[0], s.press)
        me, job, _ = s.transfer(590)
        self.assertGreater(me[2].getBounds().left(), job[2].getBounds().right())

    def test_both_ends_remain_open(self):
        s = self.film
        screen = render(s.draw, 603, 540)
        x = int(s.row[0].center / 2)
        self.assertTrue(np.all(screen[264:276, x - 6 : x + 6] == screen[0, 0]))
        self.assertFalse(s.thread.closed)
        self.assertGreater(np.linalg.norm(s.thread.stop[0] - s.thread.stop[-1]), 30)

    def test_seek_randomly_and_still_land_centered(self):
        s = self.film
        last = launch.SECONDS * launch.FPS - 1
        hold = render(s.draw, last, 540)
        frame = render(s.draw, 462.5)
        render(s.draw, 102)
        render(s.draw, 680)
        np.testing.assert_array_equal(frame, render(s.draw, 462.5))
        np.testing.assert_array_equal(hold, render(s.draw, last - 50, 540))
        np.testing.assert_array_equal(hold, render(s.draw, 783.999, 540))
        yy, xx = np.where(np.any(hold != hold[0, 0], axis=2))
        self.assertGreater(xx.max() - xx.min(), 300)
        self.assertAlmostEqual((xx.min() + xx.max() + 1) * 0.5, 480, delta=1)
        self.assertAlmostEqual((yy.min() + yy.max() + 1) * 0.5, 270, delta=1)


if __name__ == "__main__":
    unittest.main()
