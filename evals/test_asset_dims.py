"""Check JPEG marker boundary handling in assets.mjs dims()."""

import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = (ROOT / "skills" / "cinetic" / "kit" / "scripts" / "assets.mjs").as_uri()


def jpeg_dims(data: bytes) -> dict:
    script = f"""
import {{ dims }} from {json.dumps(ASSETS)};
const buf = Buffer.from({json.dumps(data.hex())}, 'hex');
console.log(JSON.stringify(dims(buf)));
"""
    out = subprocess.check_output(
        ["node", "--input-type=module", "-e", script],
        text=True,
    )
    return json.loads(out)


class AssetDimsTests(unittest.TestCase):
    def test_valid_jpeg_with_app0_and_sof0(self):
        # SOI + APP0 (16 bytes) + SOF0 (17 bytes, 1920x1080)
        head = bytes.fromhex(
            "ffd8"
            "ffe00010" + "00" * 14
            + "ffc00011080438078003011100021100031100"
        )
        self.assertEqual(jpeg_dims(head), {"w": 1920, "h": 1080})

    def test_valid_jpeg_with_fill_bytes_and_tem(self):
        # SOI + FF fill + TEM + SOF2 (640x480) + EOI
        head = bytes.fromhex(
            "ffd8"
            "ffff"
            "ff01"
            "ffc200110801e0028003011100021100031100"
            "ffd9"
        )
        self.assertEqual(jpeg_dims(head), {"w": 640, "h": 480})

    def test_rejects_fake_sof_after_sos(self):
        # SOI + SOS (10 bytes total) + scan bytes containing FF C0
        head = bytes.fromhex(
            "ffd8"
            "ffda0008010100003f00"
            "1122ffc000110812345678000000"
        )
        self.assertEqual(jpeg_dims(head), {})

    def test_rejects_fake_sof_after_eoi(self):
        # SOI + EOI + 2-byte trailing pad + fake SOF0
        head = bytes.fromhex(
            "ffd8"
            "ffd9"
            "0002"
            "ffc0001108006400c80000000000000000000000"
        )
        self.assertEqual(jpeg_dims(head), {})

    def test_rejects_invalid_segment_length_below_two(self):
        for bad_len in ("0000", "0001"):
            with self.subTest(bad_len=bad_len):
                head = bytes.fromhex(
                    "ffd8"
                    f"ffe0{bad_len}"
                    "ffc0001108006400c80000000000000000000000"
                )
                self.assertEqual(jpeg_dims(head), {})

    def test_rejects_truncated_sof_header(self):
        # SOF0 declaring length 6 (< 8 bytes required for header + dimensions)
        head = bytes.fromhex(
            "ffd8"
            "ffc0000608006400c8"
            "000000000000000000000000000000"
        )
        self.assertEqual(jpeg_dims(head), {})


if __name__ == "__main__":
    unittest.main()
