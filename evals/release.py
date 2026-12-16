"""Assemble Studio locally. No network access, Git writes, tags or publication.

Use --package-only for an install check without the launch assets. For the full
release, --media points at a local copy of the media branch. Files must match
the checksums in the tagged tree. The output directory must be new.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

from studio import ROOT, SKILL, bundle


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def notes_for(tag):
    manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
    codex = json.loads((ROOT / "plugin.json").read_text("utf-8"))
    if (codex["name"], codex["version"]) != (manifest["name"], manifest["version"]):
        raise ValueError("Codex and Claude Code must use the same plugin name and version")
    if tag != "v" + manifest["version"] or not re.fullmatch(r"v\d+\.\d+\.\d+(?:[-+][\w.-]+)?", tag):
        raise ValueError(f"{tag!r} must match the plugin version {manifest['version']}")
    headings = re.split(r"^## ", (ROOT / "CHANGELOG.md").read_text("utf-8"), flags=re.M)
    sections = [s.partition("\n")[2].strip() for s in headings
                if s.partition("\n")[0].split(" - ")[0] == f"[{tag[1:]}]"]
    if len(sections) != 1 or not sections[0]:
        raise ValueError(f"Expected one changelog section for {tag}")
    return sections[0] + "\n"


def manifest_for(tag):
    path = ROOT / "docs" / "release" / f"{tag}.sha256"
    if not path.exists() and tag != "v3.0.0":
        return {}
    media = {}
    for line in path.read_text("utf-8").splitlines():
        # A flat list of public assets. Never accept paths or shell globs.
        m = re.fullmatch(r"([0-9a-f]{64})  (cinetic-[a-z0-9.-]+\.(?:mp4|vtt|credits\.md|gif))", line)
        if not m or m[2] in media:
            raise ValueError(f"Invalid or duplicate media entry in {path.name}")
        media[m[2]] = m[1]
    if tag == "v3.0.0" and set(media) != {
        "cinetic-v3-launch" + ext for ext in (".mp4", ".en.vtt", ".credits.md", ".gif")
    }:
        raise ValueError("The launch needs its film, captions, credits and README preview")
    return media


def assemble(tag, out, media=None):
    if not __debug__:
        raise ValueError("Archive checks require Python assertions")
    notes = notes_for(tag)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "dist"
        assets = stage / "assets"
        assets.mkdir(parents=True)
        archive = assets / f"{SKILL.name}.zip"
        bundle(archive)
        shutil.copyfile(archive, archive.with_suffix(".skill"))
        if media is not None:
            for filename, expected in manifest_for(tag).items():
                source = media / filename
                if not source.is_file() or source.is_symlink() or source.stat().st_size == 0:
                    raise ValueError(f"Missing media file {filename}")
                dest = assets / filename
                shutil.copyfile(source, dest)
                if digest(dest) != expected:
                    raise ValueError(f"Incorrect SHA-256 for {filename}")
                if filename.endswith(".credits.md"):
                    notes += "\n" + dest.read_text("utf-8").strip() + "\n"
        (stage / "RELEASE_NOTES.md").write_text(notes, "utf-8", newline="\n")
        checks = "".join(f"{digest(p)}  {p.name}\n" for p in sorted(assets.iterdir()))
        (assets / "SHA256SUMS.txt").write_text(checks, "utf-8", newline="\n")
        stage.rename(out)
    print(checks, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="For example v3.0.0")
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--media", type=Path)
    mode.add_argument("--package-only", action="store_true")
    args = parser.parse_args()
    assemble(args.tag, args.out, args.media)


if __name__ == "__main__":
    main()
