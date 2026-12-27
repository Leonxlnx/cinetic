"""Small integration checks for the launch example and the GitHub downloads.

From the repository root, run python -m unittest discover -s evals.
No network, cloud renderer, secrets or Git writes are involved.
"""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

import release
from studio import FILES, ROOT

EXAMPLE = ROOT / "examples" / "loop"
sys.path.insert(0, str(EXAMPLE))
import artwork  # noqa: E402


class LoopTests(unittest.TestCase):
    def test_loop_uses_default_cover(self):
        with patch.object(artwork, "press") as render:
            runpy.run_path(str(EXAMPLE / "cover.py"))
            render.assert_called_once_with("Bloom")
        self.assertIn('cover = "Bloom"', (EXAMPLE / "cover.py").read_text("utf-8"))
        self.assertEqual(set(artwork.PAPER), {"Bloom", "Orbit", "Ripple"})

    def test_timing_and_artwork(self):
        # The same time should produce the same image, including at the seam.
        self.assertEqual((artwork.FPS, artwork.DURATION), (60, 4))
        labels = []
        for name in artwork.PAPER:
            with self.subTest(name=name):
                start = artwork.frame(name, 0)
                spread = artwork.frame(name, 1)
                self.assertEqual(start.shape, (1080, 1920, 3))
                self.assertEqual(start.dtype, np.uint8)
                self.assertGreater(np.mean(start != spread), 0.1)
                self.assertTrue(np.array_equal(start, artwork.frame(name, 4)))
                labels.append(spread[490:560, 1290:1370])
        for a, b in zip(labels, labels[1:] + labels[:1]):
            self.assertGreater(np.mean(a != b), 0.2)
        with self.assertRaises(ValueError):
            artwork.frame("Unknown", 0)


class LaunchStudyTests(unittest.TestCase):
    def test_published_timing(self):
        study = ROOT / "examples" / "launch"
        for name, count, field in (("edit", 67, "label"), ("contact", 64, "action")):
            beats = json.loads((study / (name + ".json")).read_text("utf-8"))
            frames = [row["frame"] for row in beats]
            self.assertEqual(len(frames), count)
            self.assertEqual(frames, sorted(set(frames)))
            for row, end in zip(beats, frames[1:] + [3600]):
                with self.subTest(sheet=name, frame=row["frame"]):
                    self.assertIs(type(row["frame"]), int)
                    self.assertTrue(0 <= row["frame"] < end)
                    self.assertTrue(row[field].strip())
                    if name == "edit":
                        readable = row.get("readable", row["frame"])
                        self.assertTrue(row["frame"] <= readable < end)
                        self.assertTrue(row["carry"].strip())
                        if row.get("line"):
                            self.assertTrue(readable < row["read_until"] <= 3600)

    def test_release_manifest(self):
        # The media files live on a separate branch. Their names and hashes
        # are part of the checkout and can be validated without a download.
        readme = (ROOT / "README.md").read_text("utf-8")
        for tag in ("v3.0.0", "v3.1.0"):
            with self.subTest(tag=tag):
                media = release.manifest_for(tag)
                self.assertEqual(len(media), 4)
                self.assertEqual(len(set(media.values())), len(media))
                for filename in media:
                    self.assertIn("/media/" + filename, readme)

    def test_current_notes_and_package(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
        tag = "v" + plugin["version"]
        self.assertTrue(release.notes_for(tag).strip())
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            dist = Path(temp) / "build"
            release.assemble(tag, dist)
            archive = dist / "assets" / "cinetic-studio.zip"
            self.assertEqual(archive.read_bytes(), archive.with_suffix(".skill").read_bytes())
            with ZipFile(archive) as packed:
                self.assertEqual(set(packed.namelist()), {"cinetic-studio/" + s for s in FILES})
                self.assertEqual(len(packed.namelist()), len(FILES))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.media = self.root / "media"
        self.media.mkdir()
        self.out = self.root / "dist"
        self.manifest = self.root / "docs" / "release" / "v3.0.0.sha256"
        self.manifest.parent.mkdir(parents=True)
        plugin = self.root / ".claude-plugin" / "plugin.json"
        plugin.parent.mkdir()
        meta = '{"name":"cinetic","version":"3.0.0"}\n'
        plugin.write_text(meta, encoding="utf-8")
        (self.root / "plugin.json").write_text(meta, encoding="utf-8")
        (self.root / "CHANGELOG.md").write_text(
            "# Changelog\n\n## [3.0.0] - 2026-01-02\n\nNew release.\n\n## [2.0.0]\n\nOlder.\n",
            encoding="utf-8",
        )
        self.entries = []
        for suffix in (".credits.md", ".en.vtt", ".gif", ".mp4"):
            path = self.media / ("cinetic-v3-launch" + suffix)
            path.write_bytes(("fixture " + suffix + "\n").encode())
            self.entries.append(f"{release.digest(path)}  {path.name}\n")
        self.manifest.write_text("".join(self.entries), encoding="utf-8", newline="\n")

    def build(self):
        with patch.object(release, "ROOT", self.root), redirect_stdout(io.StringIO()):
            release.assemble("v3.0.0", self.out, self.media)

    def test_verified_files_only(self):
        (self.media / "private.txt").write_text("private", "utf-8")
        self.build()
        assets = self.out / "assets"
        self.assertFalse((assets / "private.txt").exists())
        self.assertEqual((assets / "cinetic-studio.zip").read_bytes(),
                         (assets / "cinetic-studio.skill").read_bytes())
        with ZipFile(assets / "cinetic-studio.zip") as source:
            self.assertEqual(source.namelist(), sorted("cinetic-studio/" + f for f in FILES))
        checks = (assets / "SHA256SUMS.txt").read_text("utf-8").splitlines()
        self.assertEqual(len(checks), 6)
        for row in checks:
            expected, filename = row.split("  ")
            self.assertEqual(expected, release.digest(assets / filename))
        notes = (self.out / "RELEASE_NOTES.md").read_text("utf-8")
        self.assertEqual(notes, "New release.\n\nfixture .credits.md\n")
        with self.assertRaises(FileExistsError):
            self.build()

    def test_tampered_film_does_not_leave_a_build(self):
        (self.media / "cinetic-v3-launch.mp4").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_missing_caption(self):
        (self.media / "cinetic-v3-launch.en.vtt").unlink()
        with self.assertRaisesRegex(ValueError, "Missing media"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_mismatched_plugins(self):
        for name, version in (("other", "3.0.0"), ("cinetic", "2.0.0")):
            with self.subTest(name=name, version=version):
                (self.root / "plugin.json").write_text(
                    json.dumps({"name": name, "version": version}), encoding="utf-8"
                )
                with self.assertRaisesRegex(ValueError, "Codex and Claude Code"):
                    self.build()
                self.assertFalse(self.out.exists())

    def test_bad_manifest_or_version(self):
        with patch.object(release, "ROOT", self.root):
            with self.assertRaises(ValueError):
                release.notes_for("v999.0.0")
            for lines in (self.entries[:-1], self.entries * 2,
                          [self.entries[0].replace("cinetic-", "../cinetic-")]):
                self.manifest.write_text("".join(lines), "utf-8")
                with self.assertRaises(ValueError):
                    release.manifest_for("v3.0.0")


if __name__ == "__main__":
    unittest.main()
