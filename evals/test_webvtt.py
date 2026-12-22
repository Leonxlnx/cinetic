"""Draft WebVTT from visible script intervals without a rendered movie."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "skills/cinetic-studio/scripts/review.py"


class WebVTTTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "edit.json"
        self.output = self.root / "words.vtt"
        self.beats = [
            {
                "frame": 0,
                "kind": "product",
                "label": "Editor note",
                "line": "一 < b & c --> d",
                "readable": 1,
                "read_until": 45,
            },
            {
                "frame": 24,
                "kind": "action",
                "label": "Second",
                "line": "Again",
                "readable": 30,
            },
            {"frame": 60, "kind": "brand", "label": "Mark", "readable": 61},
        ]

    def review(self, *options, fps="29.97", seconds="4"):
        self.plan.write_text(json.dumps(self.beats), encoding="utf-8")
        return subprocess.run(
            [
                sys.executable,
                REVIEW,
                "--plan",
                self.plan,
                "--fps",
                fps,
                "--seconds",
                seconds,
                *options,
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_visible_copy_only_with_overlaps_and_literal_text(self):
        plain = self.review()
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertFalse(self.output.exists())
        result = self.review("--vtt", self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), json.loads(plain.stdout))
        self.assertEqual(
            self.output.read_bytes().decode("utf-8"),
            "WEBVTT\n\n"
            "00:00:00.033 --> 00:00:01.502\n一 &lt; b &amp; c --&gt; d\n\n"
            "00:00:01.001 --> 00:00:02.002\nAgain\n\n",
        )

    def test_named_plan_keeps_editorial_metadata_in_the_report_only(self):
        self.beats[0]["role"] = "Internal timing note"
        name = "Private working title"
        track = self.root / "new folder" / "visible words.vtt"
        result = self.review("--name", name, "--vtt", track)
        self.assertEqual(result.returncode, 0, result.stderr)
        film = json.loads(result.stdout)["films"][0]
        self.assertEqual(film["name"], name)
        self.assertEqual(film["script"]["lines"][0]["role"], self.beats[0]["role"])
        draft = track.read_text("utf-8")
        self.assertIn("Again", draft)
        for note in (
            name,
            self.beats[0]["role"],
            self.beats[0]["label"],
            str(self.plan),
        ):
            self.assertNotIn(note, draft)

    def test_one_frame_at_an_hour_boundary(self):
        self.beats = [dict(self.beats[0], readable=215999, read_until=216000)]
        result = self.review("--vtt", self.output, fps="60", seconds="3600")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("00:59:59.983 --> 01:00:00.000", self.output.read_text("utf-8"))

    def test_preserve_existing_file_and_reject_ambiguous_input(self):
        self.output.write_bytes(b"previous work")
        self.assertNotEqual(self.review("--vtt", self.output).returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"previous work")
        other = self.root / "other.vtt"
        result = self.review("--plan", self.plan, "--vtt", other)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(other.exists())

    def test_reject_wrong_extension_or_two_output_modes(self):
        other = self.root / "other.txt"
        self.assertNotEqual(self.review("--vtt", other).returncode, 0)
        self.assertFalse(other.exists())
        result = self.review("--html", "--vtt", self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.plan.with_suffix(".script").exists())

    def test_out_and_vtt_do_not_create_either_destination(self):
        rehearsal = self.root / "rehearsal"
        track = self.root / "drafts" / "words.vtt"
        for options in (("--out", rehearsal), ("--html", "--out", rehearsal)):
            with self.subTest(options=options):
                result = self.review(*options, "--vtt", track)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("error:", result.stderr)
                self.assertFalse(rehearsal.exists())
                self.assertFalse(track.parent.exists())

    def test_no_partial_file_for_unrepresentable_copy(self):
        for beats in (
            [dict(self.beats[-1], frame=0)],
            [self.beats[0], dict(self.beats[1], line="bad\x00line")],
            [dict(self.beats[0], readable=0, read_until=1)],
        ):
            with self.subTest(beats=beats):
                self.beats = beats
                result = self.review("--vtt", self.output, fps="2400")
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
