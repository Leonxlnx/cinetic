"""Reading-pace notes for unspaced captions in the script rehearsal."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "cinetic-studio" / "scripts"))
import review  # noqa: E402

UNASSESSED = "The whitespace-based reading-pace check did not assess this unspaced caption. Review its actual visible interval."
PACE = "Try this phrase on mute. Are any of its words already familiar?"


def plan(line, until=30):
    return [{"frame": 0, "kind": "product", "label": "intro", "line": line,
             "role": "subject", "readable": 0, "read_until": until, "sample": 10}]


class ScriptReadingPaceTests(unittest.TestCase):
    def check(self, line, until=30):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "edit.json"
            path.write_text(json.dumps(plan(line, until)), encoding="utf-8")
            return review.edit_plan(path, 240, 60, launch=True)

    def test_unspaced_caption_is_marked_unassessed(self):
        for until in (30, 180):
            with self.subTest(until=until):
                report = self.check("你的剪辑代理可以把一句话变成影片", until)
                row = report["script"]["lines"][0]
                self.assertEqual((row["words"], row["seconds"]), (1, until / 60))
                self.assertIn([0, UNASSESSED], report["questions"])

    def test_spaced_caption_uses_the_reading_pace_question(self):
        report = self.check("Your editing agent turns a sentence into a film")
        self.assertIn([0, PACE], report["questions"])
        self.assertNotIn([0, UNASSESSED], report["questions"])

    def test_single_character_caption_is_not_flagged(self):
        report = self.check("你")
        self.assertEqual(report["questions"], [[0, "Does the final frame identify the product?"]])


if __name__ == "__main__":
    unittest.main()
