"""The picture sets the length of a muxed master."""

from array import array
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


FRAMES = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/frames.mjs"


def ffmpeg(*args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *args], timeout=30)


def pictures(path):
    return ffmpeg("-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
                  "-pix_fmt", "gray", "-f", "rawvideo", "-")


@unittest.skipUnless(all(shutil.which(tool) for tool in ("node", "ffmpeg", "ffprobe")),
                     "requires Node and FFmpeg")
class MuxDuration(unittest.TestCase):
    def test_short_matching_and_long_soundtracks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "picture.mp4"
            # 100 frames at 30 fps span exactly 160,000 samples at 48 kHz.
            ffmpeg("-f", "lavfi", "-i", "testsrc2=size=90x160:rate=30", "-frames:v", "100",
                   "-c:v", "libx264", "-threads:v", "1", "-bf", "3", video)
            expected = pictures(video)
            self.assertEqual(len(expected), 100 * 90 * 160)
            peaks = {}
            for samples in (24_000, 160_000, 192_000):
                with self.subTest(samples=samples):
                    audio = root / f"sound-{samples}.wav"
                    master = root / f"master-{samples}.mp4"
                    # The loud ending of the long track starts after the last picture.
                    ffmpeg("-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
                           "-af", f"atrim=end_sample={samples},volume=6:enable='gte(t,3.4)'", audio)
                    subprocess.run(["node", FRAMES, "mux", video, "--audio", audio, "--out", master],
                                   cwd=root, check=True, capture_output=True, timeout=30)
                    actual = pictures(master)
                    self.assertEqual(len(actual) // (90 * 160), 100)
                    self.assertTrue(actual == expected, "decoded frames changed during mux")
                    pcm = ffmpeg("-i", master, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "s16le", "-")
                    # Allow one AAC frame of padding on decode.
                    self.assertAlmostEqual(len(pcm) // 2, 160_000, delta=1024)
                    # At 1.0–1.5 s only the short track should be silent.
                    half_second = 48000  # bytes at 48 kHz, mono, 16-bit
                    self.assertTrue(any(pcm[:half_second]))
                    self.assertEqual(any(pcm[2 * half_second:3 * half_second]), samples > 24_000)
                    peaks[samples] = max(array("h", pcm[2 * half_second:3 * half_second]))
            # Audio beyond the cut must not turn down the same tone inside the film.
            self.assertAlmostEqual(peaks[192_000], peaks[160_000], delta=0.02 * peaks[160_000])
