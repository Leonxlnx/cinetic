"""Check timing around a graphic join independently of the picture renderer."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import review
finally:
    sys.path.pop(0)


class Joins(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "notes.json"
        self.plan = [
            {
                "frame": 0,
                "kind": "action",
                "label": "Pick",
                "lead": "ui",
                "feature": "Find",
            },
            {
                "frame": 23,
                "kind": "result",
                "label": "Enlarge",
                "feature": "Find",
                "lead": "type",
                "join": [12, 23, 71],
                "carry": "The word safe",
                "motion": "Lift the selection",
                "line": "What stays safe?",
                "readable": 30,
                "read_until": 84,
            },
            {
                "frame": 60,
                "kind": "effect",
                "label": "Ink",
                "lead": "type",
                "carry": "The answer",
                "join": [43, 74, 98],
            },
            {"frame": 88, "kind": "brand", "label": "Return", "lead": "mark"},
        ]

    def read(self, launch=True):
        self.file.write_text(json.dumps(self.plan), encoding="utf-8")
        return review.edit_plan(self.file, 160, 60.0, launch=launch)

    def test_change_can_cross_multiple_boundaries(self):
        report = self.read()
        self.assertEqual(len(report["joins"]), 2)
        self.assertEqual(report["joins"][0]["contact"], 23)
        self.assertEqual(report["joins"][1]["beat"], 2)
        self.assertEqual(report["script"]["clear_intervals"], [[30, 84]])
        self.assertEqual(
            report["passages"][1],
            {
                "first": 23,
                "stop": 88,
                "lead": "type",
                "count": 2,
                "seconds": round(65 / 60, 4),
            },
        )
        old = self.read(False)
        self.assertNotIn("passages", old)
        self.assertNotIn("joins", old)
        self.assertEqual(old["product_frames"], report["product_frames"])

    def test_keep_contact_distinct_from_the_largest_change(self):
        joins = self.read()["joins"]
        change = [0.0] * 160
        change[12] = 50.0  # Before the first pair inside the join
        change[21] = 8.5
        change[23] = 2.0
        review.join_motion(joins, change)
        self.assertEqual(joins[0]["peak_frame"], 21)
        self.assertEqual(joins[0]["contact"], 23)
        self.assertEqual(joins[0]["contact_delta"], 2.0)
        self.assertIsNone(joins[1]["peak_frame"])
        change[98] = 12.0
        review.join_motion(joins, change)
        self.assertEqual(joins[1]["peak_frame"], 98)

    def test_unmarked_beats_break_a_run(self):
        for beat in self.plan:
            beat.update(lead="ui")
        report = self.read()
        self.assertEqual(len(report["passages"]), 1)
        self.assertTrue(any("walkthrough" in q for f, q in report["questions"]))
        del self.plan[1]["lead"]
        report = self.read()
        self.assertEqual(len(report["passages"]), 2)
        self.assertFalse(any("walkthrough" in q for f, q in report["questions"]))
        for beat in self.plan:
            beat.pop("lead", None)
            beat.pop("join", None)
        self.assertNotIn("passages", self.read())
        self.assertNotIn("joins", self.read())

    def test_invalid_leads_and_frames(self):
        for item in [
            None,
            "left",
            [],
            {},
            [0, 60, 61],
            [0, 22, 32],
            [1, 23],
            [2, 22, 18],
            [-1, 31, 40],
            [12, 23, 160],
            [23, 23, 24],
            [True, 30, 90],
            [0, 30.0, 90],
        ]:
            self.plan[1]["join"] = item
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.read()
        del self.plan[1]["join"]
        for lead in ["", "all", 4, [], {}, None]:
            self.plan[1]["lead"] = lead
            with self.subTest(lead=lead), self.assertRaises(ValueError):
                self.read()


if __name__ == "__main__":
    unittest.main()
