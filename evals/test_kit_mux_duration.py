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
            levels = {}
            tracks = (("short", 12_000), ("padded", 12_000), ("half", 24_000),
                      ("exact", 160_000), ("long", 192_000))
            for name, samples in tracks:
                with self.subTest(track=name):
                    audio = root / f"{name}.wav"
                    master = root / f"{name}.mp4"
                    # The loud ending of the long track starts after the last picture.
                    filters = f"atrim=end_sample={samples},volume=6:enable='gte(t,3.4)'"
                    if name == "padded":
                        filters += ",apad=whole_len=160000"
                    ffmpeg("-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
                           "-af", filters, audio)
                    subprocess.run(["node", FRAMES, "mux", video, "--audio", audio, "--out", master],
                                   cwd=root, check=True, capture_output=True, timeout=30)
                    actual = pictures(master)
                    self.assertEqual(len(actual) // (90 * 160), 100)
                    self.assertTrue(actual == expected, "decoded frames changed during mux")
                    pcm = ffmpeg("-i", master, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "s16le", "-")
                    # Allow one AAC frame of padding on decode.
                    self.assertAlmostEqual(len(pcm) // 2, 160_000, delta=1024)
                    # At 1.0–1.5 s only the short tracks should be silent.
                    half_second = 48000  # bytes at 48 kHz, mono, 16-bit
                    self.assertTrue(any(pcm[:half_second]))
                    self.assertEqual(any(pcm[2 * half_second:3 * half_second]), samples > 24_000)
                    # Compare energy from 50 to 200 ms, within every track.
                    levels[name] = sum(x * x for x in array("h", pcm[4800:19200]))
            # A 250 ms sound is shorter than the meter's first 400 ms block.
            # Its level should be the same whether mux or the editor adds silence.
            self.assertAlmostEqual(levels["short"], levels["padded"], delta=0.04 * levels["padded"])
            # Audio beyond the cut must not turn down the same tone inside the film.
            self.assertAlmostEqual(levels["long"], levels["exact"], delta=0.04 * levels["exact"])

    def test_terminal_cue(self):
        # A 1 ms lookahead must not swallow a click in the last half millisecond.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "picture.mp4"
            ffmpeg("-f", "lavfi", "-i", "testsrc2=size=90x160:rate=30:duration=2",
                   "-c:v", "libx264", "-threads:v", "1", video)
            for end in (24_000, 96_000):
                with self.subTest(end=end):
                    audio = root / f"click-{end}.wav"
                    master = root / f"master-{end}.mp4"
                    ffmpeg("-f", "lavfi", "-i", "sine=frequency=2000:sample_rate=48000",
                           "-af", f"atrim=end_sample=24,adelay={end - 24}S:all=1", audio)
                    subprocess.run(["node", FRAMES, "mux", video, "--audio", audio, "--out", master],
                                   cwd=root, check=True, capture_output=True, timeout=30)
                    pcm = array("h", ffmpeg("-i", master, "-map", "0:a:0", "-ac", "1",
                                            "-ar", "48000", "-f", "s16le", "-"))
                    peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
                    self.assertGreater(abs(pcm[peak]), 1000)
                    self.assertIn(peak, range(end - 24, end))
