"""Keep cached music bytes and their source receipts together, using local fixtures."""
import functools
import http.server
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import threading
import unittest
import wave

SCRIPT = Path(__file__).resolve().parents[1] / "skills/cinetic/kit/scripts/sfx.mjs"


@unittest.skipUnless(shutil.which("node"), "requires Node")
class MusicCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        sources = self.root / "sources"
        sources.mkdir()
        self.film = self.root / "film"
        self.film.mkdir()
        # Pulses give the optional native tempo analyzer a measurable rhythm.
        for name, amplitude in (("one", 6000), ("two", 12000)):
            with wave.open(str(sources / f"{name}.wav"), "wb") as recording:
                recording.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                pulse = b"".join(struct.pack("<h", amplitude if (i // 8) % 2 else -amplitude)
                                 for i in range(800)) + bytes(6400)
                recording.writeframes(pulse * 4)
        self.sources = sources
        requests = self.requests = []

        class Handler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                super().do_GET()

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(Handler, directory=str(sources)))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def fetch(self, name, alias="bed"):
        return subprocess.run([
            "node", str(SCRIPT), "music", f"http://127.0.0.1:{self.server.server_port}/{name}.wav",
            "--as", alias, "--page", f"https://example.com/{name}", "--licence", "cc0",
            "--credit", name,
        ], cwd=self.film, capture_output=True, text=True, timeout=20)

    def test_alias_collision_preserves_recording_and_receipt(self):
        first = self.fetch("one")
        self.assertEqual(first.returncode, 0, first.stderr)
        music = self.film / "public/music"
        audio = (music / "bed.wav").read_bytes()
        self.assertEqual(audio, (self.sources / "one.wav").read_bytes())
        repeated = self.fetch("one")
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(self.requests, ["/one.wav"])
        receipt = (music / "music.json").read_bytes()
        collision = self.fetch("two")
        self.assertNotEqual(collision.returncode, 0)
        self.assertIn("--as", collision.stderr)
        self.assertEqual((music / "bed.wav").read_bytes(), audio)
        self.assertEqual((music / "music.json").read_bytes(), receipt)
        self.assertEqual(self.requests, ["/one.wav"])
        renamed = self.fetch("two", "alternative")
        self.assertEqual(renamed.returncode, 0, renamed.stderr)
        self.assertEqual((music / "alternative.wav").read_bytes(), (self.sources / "two.wav").read_bytes())
        index = json.loads((music / "music.json").read_text("utf-8"))
        self.assertEqual(index["bed"]["credit"], "one")
        self.assertEqual(index["alternative"]["credit"], "two")

    def test_unregistered_cached_file_is_not_given_an_unverified_source(self):
        music = self.film / "public/music"
        music.mkdir(parents=True)
        audio = (self.sources / "one.wav").read_bytes()
        (music / "bed.wav").write_bytes(audio)
        result = self.fetch("two")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--as", result.stderr)
        self.assertEqual((music / "bed.wav").read_bytes(), audio)
        self.assertFalse((music / "music.json").exists())
        self.assertEqual(self.requests, [])
