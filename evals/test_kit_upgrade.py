"""Run the installed kit against a film scaffolded with an earlier copy."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "skills/cinetic/kit"


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class KitUpgrade(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.kit = self.root / "installed kit"
        for folder in ("scripts", "src", "starter"):
            shutil.copytree(KIT / folder, self.kit / folder)
        shutil.copy(KIT / "package.json", self.kit)
        self.film = self.root / "my project"
        self.invoke("--no-install")
        (self.film / "src/films/main/Film.tsx").write_text("my film")
        (self.kit / "src/Sheet.tsx").write_text("new sheet")
        (self.kit / "scripts/new.mjs").write_text("new")
        (self.kit / "scripts/assets.mjs").unlink()

    def invoke(self, *args, ok=True):
        run = subprocess.run(["node", str(self.kit / "scripts/new-film.mjs"), str(self.film), *args],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode == 0, ok, run.stderr)
        return run.stdout if ok else run.stderr

    def snapshot(self):
        return {p.relative_to(self.film): p.read_bytes()
                for p in self.film.rglob("*") if p.is_file()}

    def test_round_trip(self):
        before = self.snapshot()
        preview = self.invoke("--upgrade")
        for name in ("new.mjs", "Sheet.tsx", "assets.mjs"):
            self.assertIn(name, preview)
        self.assertEqual(self.snapshot(), before)
        self.invoke("--upgrade", "--apply")
        self.assertEqual((self.film / "src/Sheet.tsx").read_text(), "new sheet")
        self.assertEqual((self.film / "src/films/main/Film.tsx").read_text(), "my film")
        self.assertFalse((self.film / "scripts/assets.mjs").exists())
        self.assertTrue((self.film / "scripts/new.mjs").exists())
        self.invoke("--upgrade", "--apply")
        backup, = self.root.glob(".cinetic-backup-*")
        self.invoke("--restore", str(backup), "--apply")
        self.assertEqual(self.snapshot(), before)

    def test_local_edit_stops_the_entire_upgrade(self):
        (self.film / "scripts/frames.mjs").write_text("custom")
        before = self.snapshot()
        self.invoke("--upgrade", "--apply", ok=False)
        self.assertEqual(self.snapshot(), before)

    def test_link_to_another_project(self):
        sheet = self.film / "src/Sheet.tsx"
        original = self.root / "other.tsx"
        sheet.rename(original)
        try:
            sheet.symlink_to(original)
        except OSError as error:
            if getattr(error, "winerror", None) != 1314:
                raise
            # A directory junction needs no symlink privilege. Link the parent of the same sheet.
            original.rename(sheet)
            source = sheet.parent.rename(self.root / "other src")
            original = source / sheet.name
            junction = "require('node:fs').symlinkSync(process.argv[1], process.argv[2], 'junction')"
            subprocess.run(["node", "-e", junction, str(source), str(sheet.parent)], check=True)
        message = self.invoke("--upgrade", "--apply", ok=False)
        self.assertIn("Not a regular file or folder", message)
        self.assertTrue(sheet.samefile(original))
        self.assertFalse(list(self.root.glob(".cinetic-backup-*")))
        self.assertEqual(original.read_bytes(), (KIT / "src/Sheet.tsx").read_bytes())

    def test_interrupted_write(self):
        # Add one file before the failing write to test unwinding in reverse.
        (self.kit / "src/kit/extra").mkdir()
        (self.kit / "src/kit/extra/index.ts").write_text("new")
        hook = self.root / "fail.cjs"
        hook.write_text("""
const fs = require('node:fs');
const write = fs.writeFileSync;
fs.writeFileSync = function (fd, data, ...args) {
  if (Buffer.isBuffer(data) && data.toString() === 'new sheet') throw Error('write failed');
  return write(fd, data, ...args);
};
""")
        before = self.snapshot()
        result = subprocess.run(["node", "--require", str(hook), str(self.kit / "scripts/new-film.mjs"),
                                 str(self.film), "--upgrade", "--apply"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("write failed", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_wrong_backup(self):
        self.invoke("--upgrade", "--apply")
        backup, = self.root.glob(".cinetic-backup-*")
        self.film = self.film.rename(self.root / "different project")
        before = self.snapshot()
        self.invoke("--restore", str(backup), "--apply", ok=False)
        self.assertEqual(self.snapshot(), before)

    def test_package_with_utf8_bom(self):
        package = self.film / "package.json"
        original = b"\xef\xbb\xbf" + package.read_bytes()
        package.write_bytes(original)
        self.assertIn("Preview only", self.invoke("--upgrade"))
        self.invoke("--upgrade", "--apply")
        self.assertEqual(package.read_bytes(), original)

    def test_changed_dependencies(self):
        (self.film / "package.json").write_text("{}")
        before = self.snapshot()
        self.invoke("--upgrade", "--apply", ok=False)
        self.assertEqual(self.snapshot(), before)
