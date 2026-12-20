"""Exercise review output collisions with a disposable silent movie."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REVIEW = Path(__file__).resolve().parents[1] / "skills/cinetic-studio/scripts/review.py"
CUES = b"frame,action\n0,Opening scene\n"
EDIT = b'[{"frame":0,"kind":"product","label":"Opening scene"}]'


class ReviewInputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "proof"
        self.out.mkdir()
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=size=64x48:rate=10",
            "-frames:v", "4", "-c:v", "ffv1", "clip.mkv",
        ], cwd=self.root, check=True)

    def review(self, *args):
        return subprocess.run([
            sys.executable, REVIEW, "clip.mkv", "--silent", "--out", "proof", *args,
        ], cwd=self.root, text=True, capture_output=True)

    def assert_rejected(self, *args):
        before = {p: p.read_bytes() for p in self.out.iterdir()}
        result = self.review(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("overwrite", result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in self.out.iterdir()})

    def test_relative_cues(self):
        (self.out / "delta.csv").write_bytes(CUES)
        self.assert_rejected("--cues", "proof/../proof/delta.csv")

    def test_absolute_edit(self):
        edit = self.out / "report.json"
        edit.write_bytes(EDIT)
        self.assert_rejected("--edit", edit)

    def test_linked_sheet(self):
        cues = self.root / "cues.csv"
        cues.write_bytes(CUES)
        try:
            (self.out / "overview.png").hardlink_to(cues)
        except OSError as error:
            self.skipTest(str(error))
        self.assert_rejected("--cues", cues)

    def test_linked_scan(self):
        cues = self.root / "cues.csv"
        cues.write_bytes(CUES)
        try:
            (self.out / "scan-00001-8-8.png").symlink_to(cues)
        except OSError as error:
            self.skipTest(str(error))
        self.assert_rejected("--cues", cues, "--detail", "1", "8", "8")

    def test_invalid_frame_preserves_cues(self):
        cues = self.out / "delta.csv"
        cues.write_bytes(CUES)
        result = self.review("--cues", cues, "--frame", "99")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(cues.read_bytes(), CUES)

    def test_regenerate(self):
        cues = self.out / "cues.csv"
        cues.write_bytes(CUES)
        for _ in range(2):
            result = self.review("--cues", cues)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(cues.read_bytes(), CUES)
            self.assertTrue((self.out / "report.json").is_file())
