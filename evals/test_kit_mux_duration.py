"""The picture sets the length of a muxed master."""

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
    def test_music_ends_before_or_after_the_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "picture.mp4"
            ffmpeg("-f", "lavfi", "-i", "testsrc2=size=90x160:rate=30:duration=2",
                   "-c:v", "libx264", "-threads:v", "1", video)
            expected = pictures(video)
            self.assertEqual(len(expected), 60 * 90 * 160)
            for duration in (0.5, 3):
                with self.subTest(music_seconds=duration):
                    audio = root / f"music-{duration}.wav"
                    master = root / f"master-{duration}.mp4"
                    ffmpeg("-f", "lavfi", "-i", f"sine=frequency=880:sample_rate=48000:duration={duration}", audio)
                    subprocess.run(["node", FRAMES, "mux", video, "--audio", audio, "--out", master],
                                   cwd=root, check=True, capture_output=True, timeout=30)
                    actual = pictures(master)
                    self.assertEqual(len(actual) // (90 * 160), 60)
                    self.assertTrue(actual == expected, "decoded frames changed during mux")
                    pcm = ffmpeg("-i", master, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "s16le", "-")
                    # Allow one AAC frame of padding on decode.
                    self.assertAlmostEqual(len(pcm) // 2, 2 * 48000, delta=1024)
                    # At 1.0–1.5 s the short track is silent and the long one still plays.
                    half_second = 48000  # bytes at 48 kHz, mono, 16-bit
                    self.assertTrue(any(pcm[:half_second]))
                    self.assertEqual(any(pcm[2 * half_second:3 * half_second]), duration > 2)
