"""One-word palette edit, frame reproducibility and safe output paths."""

from pathlib import Path
import sys
import tempfile
import unittest

import cv2 as cv
import numpy as np

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "jump"
sys.path.insert(0, str(EXAMPLE))
try:
    import ink
    import spring
finally:
    sys.path.pop(0)


class JumpTests(unittest.TestCase):
    def test_edit_shown_in_the_film(self):
        self.assertIn('ink = "Cobalt"', (EXAMPLE / "ink.py").read_text("utf-8"))
        self.assertEqual(ink.ink, "Cobalt")
        self.assertEqual((spring.FPS, spring.FRAMES, spring.IMPACT), (60, 300, 225))
        self.assertEqual(set(spring.INKS), {"Cobalt", "Coral", "Lagoon"})
        self.assertGreater(ink.shutter(spring.IMPACT / spring.FPS), ink.shutter(0))

    def test_palette_preserves_the_print(self):
        # A smaller proof is included. Check the actual colors and alignment,
        # allowing for compression and minor raster differences between platforms.
        paper = np.array([250, 249, 246], np.int16)
        with tempfile.TemporaryDirectory() as temp:
            masks = []
            for palette in spring.INKS:
                with self.subTest(palette=palette):
                    path = Path(temp) / "nested" / f"{palette}.png"
                    self.assertEqual(ink.write(palette, 270, path), path)
                    data = np.frombuffer(path.read_bytes(), np.uint8)
                    still = cv.imdecode(data, cv.IMREAD_COLOR)
                    self.assertEqual(still.shape, (1080, 1920, 3))
                    proof = cv.imdecode(np.frombuffer(
                        (EXAMPLE / f"{palette.lower()}.webp").read_bytes(), np.uint8
                    ), cv.IMREAD_COLOR)
                    self.assertEqual(proof.shape, (270, 480, 3))
                    thumb = cv.resize(still, (480, 270), interpolation=cv.INTER_AREA)
                    self.assertLess(float(cv.absdiff(proof, thumb).mean()), 6.5)
                    mask = np.max(np.abs(thumb[:, :, ::-1] - paper), axis=2) > 40
                    self.assertGreater(float(mask.mean()), .05)
                    masks.append(mask)
                    with self.assertRaises(FileExistsError):
                        ink.write(palette, 270, path)
                    self.assertEqual(path.read_bytes(), data.tobytes())
        for mask in masks[1:]:
            self.assertLess(float(np.mean(mask != masks[0])), .04)

    def test_subframe_order_and_errors(self):
        before = ink.frame(152.25, "Cobalt")
        self.assertEqual(before.dtype, np.uint8)
        self.assertGreater(np.mean(before != ink.frame(152.75, "Cobalt")), .001)
        self.assertTrue(np.array_equal(before, ink.frame(152.25, "Cobalt")))
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "frame.png"
            for value in (300, -1):
                with self.assertRaises(ValueError):
                    ink.write("Coral", value, target)
            with self.assertRaises(ValueError):
                ink.write("Blue", 270, target)
            with self.assertRaises(ValueError):
                ink.write("Lagoon", 270, target.with_suffix(".mp4"))
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
