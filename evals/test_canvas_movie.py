"""The offline Canvas exporter validates assets and timelines before rendering."""

import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

from studio import SKILL

sys.path.insert(0, str(SKILL / "scripts"))
try:
    import canvas_movie as cm
finally:
    sys.path.pop(0)


class CanvasTests(unittest.TestCase):
    def test_source_and_non_ascii_asset(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "été #1.html"
            path.touch()
            root, url = cm.source(path, None)
            self.assertEqual(root, path.parent)
            self.assertEqual(cm.asset(root, url), path)
            self.assertIn(quote(path.name), url)
            self.assertTrue(url.endswith("?cinetic=render"))
            for key in cm.STUDIES:
                root, url = cm.source(None, key)
                self.assertEqual(
                    cm.asset(root, url), SKILL.resolve() / "assets" / "studies.html"
                )
                self.assertTrue(url.endswith("#" + key))

    def test_deny_other_origins_and_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            here = Path(temp).resolve() / "movie"
            here.mkdir()
            (here.parent / "other.js").touch()
            (here / "other.js").touch()
            for item in (
                "/../other.js",
                "/..%2Fother.js",
                "/..%5cother.js",
                "/..%00",
                "/file:name",
                "/D:/other.js",
                "//other.js",
                "/",
            ):
                with self.assertRaises((ValueError, OSError), msg=item):
                    cm.asset(here, cm.SITE + item)
            for url in (
                "http://cinetic.invalid/other.js",
                "file:///other.js",
                "https://else.invalid/other.js",
            ):
                with self.assertRaises(ValueError):
                    cm.asset(here, url)
            try:
                (here / "link.js").symlink_to(here.parent / "other.js")
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                cm.asset(here, cm.SITE + "/link.js")

    def test_interval_and_dimensions(self):
        data = [1920, 1080, 60, 780, [120, 360]]
        self.assertEqual(cm.spec(data, 960), (960, 540, 60, 780, {120, 360}))
        self.assertEqual(cm.spec([720, 1280, 30, 1, []], 360)[:2], (360, 640))
        for w in (0, -2, 3840, 641, 1000):
            with self.assertRaises(ValueError):
                cm.spec(data, w)
        for i, value in (
            (0, 0),
            (1, True),
            (2, 29.97),
            (3, -1),
            (4, "30"),
            (4, [12.5]),
            (4, [780]),
            (4, [-1]),
        ):
            wrong = data.copy()
            wrong[i] = value
            with self.assertRaises(ValueError):
                cm.spec(wrong)

    def test_dont_start_browser_or_clobber_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            original = root / "done.png"
            original.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                cm.export(None, root, "", original, frame=0)
            self.assertEqual(original.read_bytes(), b"keep")
            for bad in (
                {"frame": 1},
                {"samples": 17},
                {"shutter": 2},
                {"threads": 0},
                {"workers": 0},
            ):
                with self.assertRaises(ValueError):
                    cm.export(None, root, "", root / "new.mp4", **bad)
            with self.assertRaises(ValueError):
                cm.export(None, root, "", root / "new.png", frame=0, span=[0, 5])
            self.assertEqual(list(root.iterdir()), [original])


if __name__ == "__main__":
    unittest.main()
