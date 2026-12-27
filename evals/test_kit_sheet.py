"""Check the lifetime of frames sampled from local videos."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ASSETS = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/assets.mjs"


@unittest.skipUnless(shutil.which("node"), "The film kit needs Node.js")
class AssetSheetTests(unittest.TestCase):
    def test_sampled_frames_are_removed_even_when_output_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=160x90:d=1",
                "-c:v", "libx264", root / "clip.mp4",
            ], check=True)
            for output in ("sheet.png", "sheet.invalid"):
                with self.subTest(output=output):
                    scratch = root / (output + ".tmp")
                    scratch.mkdir()
                    keep = scratch / "cinetic-sheet-prior.png"
                    keep.write_bytes(b"keep")
                    result = subprocess.run([
                        "node", ASSETS, "sheet", "clip.mp4", "--scan", "3", "--out", output,
                    ], cwd=root, capture_output=True, env={
                        **os.environ, "TMPDIR": str(scratch), "TMP": str(scratch), "TEMP": str(scratch),
                    })
                    if output == "sheet.png":
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn(b"3 cells (0 missing)", result.stdout)
                        self.assertTrue((root / output).read_bytes().startswith(b"\x89PNG"))
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(b"sheet: ffmpeg failed", result.stderr)
                    self.assertEqual(list(scratch.iterdir()), [keep])
                    self.assertEqual(keep.read_bytes(), b"keep")

    def test_scan_follows_the_picture_interval(self):
        # The three seconds of video may start late or end before the audio.
        source = ("color=red:s=90x160:r=10:d=3,"
                  "drawbox=color=lime:t=fill:enable='between(n,10,19)',"
                  "drawbox=color=blue:t=fill:enable='gte(n,20)'")
        for ext, codec, delay, length in (("mp4", "libx264", 0, 12),
                                          ("mp4", "libx264", 5, 8),
                                          ("webm", "libvpx-vp9", 2, 12)):
            with self.subTest(ext=ext, delay=delay), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                clip = root / f"clip.{ext}"
                subprocess.run([
                    "ffmpeg", "-v", "error", "-itsoffset", str(delay), "-f", "lavfi", "-i", source,
                    "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono:d={length}",
                    "-fps_mode", "passthrough", "-c:v", codec, "-threads", "1", clip,
                ], check=True)
                self.assert_rgb_sheet(clip)

    def test_scan_streamed_webm_without_duration(self):
        # A non-seekable WebM output has neither a track nor a container duration.
        # Account for the delayed start and ignore the audio past the last picture.
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / "stream.webm"
            source = ("color=red:s=90x160:r=10:d=9,"
                      "drawbox=color=lime:t=fill:enable='between(n,30,59)',"
                      "drawbox=color=blue:t=fill:enable='gte(n,60)'")
            clip.write_bytes(subprocess.check_output([
                "ffmpeg", "-v", "error", "-itsoffset", "4", "-f", "lavfi", "-i", source,
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=16", "-fps_mode", "passthrough",
                "-c:v", "libvpx-vp9", "-threads", "1", "-f", "webm", "pipe:1",
            ]))
            self.assert_rgb_sheet(clip)

    def test_scan_keeps_the_requested_frames_in_a_half_second_clip(self):
        # At 24 fps the quarter points of a half-second clip are frames 3, 6 and 9.
        # Rounding 0.125 and 0.375 to centiseconds seeks one frame too far.
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / "clip.mp4"
            source = ("color=black:s=90x160:r=24:d=0.5,"
                      "drawbox=color=red:t=fill:enable='eq(n,3)',"
                      "drawbox=color=lime:t=fill:enable='eq(n,6)',"
                      "drawbox=color=blue:t=fill:enable='eq(n,9)'")
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-c:v", "libx264", clip,
            ], check=True)
            self.assert_rgb_sheet(clip)

    def assert_rgb_sheet(self, clip):
        root = clip.parent
        subprocess.run([
            "node", ASSETS, "sheet", clip, "--scan", "3", "--cell", "160",
        ], cwd=root, check=True, stdout=subprocess.PIPE)
        # Read one row through all three cell centres, clear of the labels.
        row = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", root / "sheet.png", "-vf", "crop=iw:1:0:57",
            "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
        ])
        for channel, x in enumerate((92, 264, 436)):
            rgb = row[3 * x:3 * x + 3]
            self.assertGreater(rgb[channel], max(rgb[:channel] + rgb[channel + 1:]) + 100)

    def test_empty_seek_uses_the_last_picture(self):
        # At 1 fps the final seek is at 2.7 s, past the last picture at 2 s.
        slow = "color=red:s=160x90:r=1:d=3,drawbox=color=lime:t=fill:enable='eq(n,2)'"
        # Pictures at 0, 8.5, 9 and 9.5 s. The 9.7 s seek still needs a retry.
        # Estimating the last frame from the average rate would seek to 7.5 s.
        sparse = ("color=red:s=160x90:r=2:d=10,drawbox=color=lime:t=fill:enable='eq(n,19)',"
                  "select='eq(n,0)+eq(n,17)+eq(n,18)+eq(n,19)'")
        tail = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=15", "-fps_mode", "vfr"]
        # A one-frame proxy precedes the default portrait track. Seeking to the
        # proxy's last timestamp (0 s) would repeat the red opening picture.
        proxy = ["-f", "lavfi", "-i", "color=blue:s=160x90:r=1:d=1",
                 "-map", "1:v", "-map", "0:v", "-disposition:v:0", "0", "-disposition:v:1", "default"]
        for source, extra in ((slow, []), (sparse, tail), (slow.replace("160x90", "90x160"), proxy)):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                subprocess.run([
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, *extra,
                    "-c:v", "libx264", "-bf", "0", root / "clip.mp4",
                ], check=True)
                self.assert_last_picture_is_green(root)

    def test_long_clip_with_a_held_last_picture(self):
        # Loop ten seconds without re-encoding. The packet list for 50 min at
        # 60 fps exceeds 8 MiB. Hold the final green picture for two seconds
        # and start the file at 1 h so the probe needs absolute timestamps.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "color=red:s=64x36:r=60:d=10,drawbox=color=lime:t=fill:enable='eq(n,599)'",
                "-c:v", "libx264", "-preset", "ultrafast", "-g", "120", root / "unit.mp4",
            ], check=True)
            subprocess.run([
                "ffmpeg", "-v", "error", "-stream_loop", "299", "-i", root / "unit.mp4",
                "-c:v", "copy", "-bsf:v", "setts=duration='if(eq(N,179999),120*DURATION,DURATION)'",
                "-output_ts_offset", "3600", root / "clip.mp4",
            ], check=True)
            self.assert_last_picture_is_green(root)

    def assert_last_picture_is_green(self, root):
        result = subprocess.run([
            "node", ASSETS, "sheet", "clip.mp4", "--scan", "3", "--cell", "160",
        ], cwd=root, check=True, stdout=subprocess.PIPE)
        self.assertIn(b"3 cells (0 missing)", result.stdout)
        # Centre of the third cell, clear of the labels and gutters.
        r, g, b = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", root / "sheet.png", "-vf", "crop=1:1:436:57",
            "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
        ])
        self.assertGreater(g, max(r, b) + 100)
