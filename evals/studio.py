"""Check a fresh Studio install offline. Run from a checkout with the optional dependencies."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "cinetic-studio"
FILES = (
    "LICENSE.txt",
    "SKILL.md",
    "agents/openai.yaml",
    "assets/review.html",
    "assets/pair.html",
    "assets/script.html",
    "references/catalog.json",
    "references/directing.md",
    "references/launch.md",
    "references/tools.md",
    "references/type-and-vfx.md",
    "scripts/kinetic.py",
    "scripts/lettering.py",
    "scripts/motion.py",
    "scripts/review.py",
    "scripts/rhythm.py",
    "scripts/sound.py",
    "scripts/stage.py",
    "scripts/study.py",
)


def bundle(archive):
    """Package the skill with one root and an explicit allowlist."""
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as out:
        for name in FILES:
            p = SKILL / name
            assert not p.is_symlink() and p.resolve().is_relative_to(SKILL.resolve())
            data = p.read_bytes()
            text = data.decode("utf-8")
            assert "\r" not in text and not text.startswith("\ufeff")
            if p.suffix == ".py":
                compile(text, name, "exec")
            if p.suffix == ".md":
                for link in re.findall(r"\]\(([^)]+)\)", text):
                    if link.startswith("https://"):
                        continue
                    target = (p.parent / link.split("#")[0]).resolve()
                    assert target.relative_to(SKILL.resolve()).as_posix() in FILES, link
            spec = zipfile.ZipInfo(f"{SKILL.name}/{name}", date_time=(2026, 12, 12, 0, 0, 0))
            spec.create_system = 3
            spec.external_attr = 0o100644 << 16
            out.writestr(spec, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as check:
        assert check.testzip() is None
        for name in FILES:
            assert check.read(f"{SKILL.name}/{name}") == (SKILL / name).read_bytes()


def example_font(user_font):
    if user_font:
        return user_font.resolve(strict=True)
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(path).is_file():
            return Path(path)
    raise RuntimeError("Pass --font with a local sans TTF or OTF.")


def exercise(root, font):
    import numpy as np

    scripts = root / SKILL.name / "scripts"
    sys.path.insert(0, str(scripts))
    import kinetic as kt
    import lettering as lt
    import skia as sk
    import motion
    import review
    import study
    import stage as st

    def cli(script, *args):
        return subprocess.check_output(
            [sys.executable, "-B", scripts / script, *args], cwd=root, encoding="utf-8"
        )

    print("Checking shaped title motion, matched pixels and script intervals")
    line = kt.title(font, "Take it or leave it", size=118)
    groups = kt.Phrase(line, ["Take it", "or", "leave it"])
    early = groups.at(13, (0, 20, 40), duration=12, lead=5)
    assert early[0].phase == 1 and early[1].phase == 0
    assert abs(sum(early[0].box[::2]) / 2 - 960) < 0.02
    final = groups.at(63, (0, 20, 40), duration=12, lead=5)
    assert all(v.phase == 1 and abs(v.dx) < 0.002 for v in final)
    assert [v.ink.start for v in final] == [0, 8, 11]
    frame = sk.Surface(1920, 1080)
    canvas = frame.getCanvas()
    paint = sk.Paint(AntiAlias=True, Color=0xFF202223)
    for i in (0, 17, 26, 52):
        canvas.clear(0)
        for word in groups.at(i, (0, 20, 40), duration=12, lead=5):
            word.draw(canvas, 0xFF202223, blur=4, lift=90, mask=True, accent=0xFF217DC6)
    result = frame.makeImageSnapshot().toarray()
    canvas.clear(0)
    kt.divide(canvas, line, paint, 0)
    reference = frame.makeImageSnapshot().toarray()
    assert np.abs(reference.astype(float) - result).mean() < 0.1
    canvas.clear(0)
    kt.divide(canvas, line, paint, 123, normal=(1, 0.3), slide=-23)
    assert np.any(frame.makeImageSnapshot().toarray() != reference)
    kt.roll(canvas, line, kt.title(font, "A shorter line"), 0.5, paint)
    # A sweeping accent can hit a letter between clean frame centers.
    fixed = np.zeros((31, 31), np.float32)
    fixed[10, 7:24] = fixed[20, 7:24] = 1
    fixed[10:21, 7] = fixed[10:21, 23] = 1
    mark = np.zeros_like(fixed)
    mark[15, [1, 7, 15, 23, 29]] = 1
    mark[6, 4] = 0.06
    hit = kt.ink_contacts(fixed, mark)
    assert hit.dtype == np.bool_ and np.flatnonzero(hit[15]).tolist() == [7, 23]
    assert kt.ink_contacts(fixed, mark, gap=4).sum() == 2
    assert kt.ink_contacts(fixed, mark, gap=5).sum() == 3
    assert kt.ink_contacts(fixed, mark, gap=5, threshold=.05)[6, 4]
    assert not kt.ink_contacts(fixed, mark, gap=4, threshold=.05)[6, 4]
    assert np.array_equal(kt.ink_contacts(fixed, mark, gap=99), mark >= 1 / 16)

    # Keep one set of four letters in two different shaped lines.
    start = kt.title(font, "unread", size=158)
    end = kt.title(font, "read aloud", size=145, tracking=-.01)
    link = kt.SharedText(start, end, "read")
    assert len(link.leaving) == 2 and len(link.entering) == 5
    for u, full in [(0, start), (1, end)]:
        assert np.allclose(tuple(link.path(u).computeTightBounds()), full.select("read").ink)
        canvas.clear(0)
        canvas.drawPath(full.path, paint)
        complete = frame.makeImageSnapshot().toarray()
        canvas.clear(0)
        link.draw(canvas, u, paint)
        assert np.array_equal(complete, frame.makeImageSnapshot().toarray())
    link.draw(canvas, .3, paint)
    link.draw(canvas, .7, paint)
    assert np.allclose(link.path(.4, offset=(0, 20)).computeTightBounds().top(),
                       link.path(.4).computeTightBounds().top() + 20)
    try:
        kt.SharedText(start, end, "un")
        raise AssertionError("A missing selection cannot persist")
    except ValueError:
        pass
    yy, xx = np.indices((19, 23))
    a = np.repeat((xx * 8)[..., None], 3, axis=2).astype(np.uint8)
    b = 244 - a
    transition = kt.PixelPass(a, b, xx + yy, cell=5, seed=3)
    assert np.array_equal(transition.at(0), a) and np.array_equal(transition.at(1), b)
    mid = transition.at(0.5)
    assert np.array_equal(mid, transition.at(0.5))
    assert np.array_equal(mid[0, 0], b[0, 0]) and np.array_equal(mid[-1, -1], a[-1, -1])
    title_alpha = kt.ink_mask(line, (0, 360, 1920, 360))
    assert np.array_equal((title_alpha * 255).round(), reference[360:720, :, 3])
    ink = np.zeros((22, 6), dtype=np.float32)
    ink[12:14, :4] = 1
    end = np.zeros_like(ink)
    end[0:3, 1:5] = .8
    end[18:21, 1:5] = 1
    flow = kt.InkFlow(ink, end, guide=14)
    assert np.array_equal(flow.at(0), ink) and np.array_equal(flow.at(1), end)
    middle = flow.at(.5)
    assert np.allclose(middle.sum(0), .5 * (ink + end).sum(0))
    assert np.all(middle[10:13, 1:4] == 0)
    assert np.allclose(middle[:, -1], 0)
    delayed = flow.at(.5, stagger=.5)
    assert np.array_equal(delayed[:, 0], end[:, 0])
    assert np.array_equal(delayed[:, 5], ink[:, 5])
    edit_file = root / "words.json"
    edit_file.write_text(json.dumps([
        dict(frame=0, kind="copy", label="Opening", line="Listen to this", readable=5, read_until=61),
        dict(frame=40, kind="effect", label="Wipe", line="Listen to this again", readable=53,
             read_until=120, role="proof"),
        dict(frame=120, kind="brand", label="End", readable=121)
    ]), encoding="utf-8")
    plan = json.loads(cli("review.py", "--plan", edit_file, "--fps", "60", "--seconds", "4"))
    assert plan["script"]["clear_frames"] == 115
    assert plan["script"]["gaps"] == [[0, 5], [120, 240]]
    assert plan["script"]["lines"][-1]["role"] == "proof"

    series = json.loads(cli("review.py", "--plan", edit_file, "--plan", edit_file,
                            "--fps", "60", "--seconds", "4", "--name", "First",
                            "--name", "</script><bogus>", "--html", "--out", "rehearsal"))
    assert [r["phrase"] for r in series["shared"]] == ["listen to this", "listen to this again"]
    assert series["shared"][0]["occurrences"] == [[0, 5], [1, 5]]
    content = (root / "rehearsal" / "index.html").read_text(encoding="utf-8")
    assert "<bogus>" not in content and r"\u003cbogus>" in content and str(root) not in content
    assert "/*SCRIPT_DATA*/" not in content

    print("Checking the offline catalog and the lettering tools")
    for name in ("sound.py", "rhythm.py", "lettering.py", "review.py", "study.py"):
        assert "usage" in cli(name, "--help").lower()
    options = cli("sound.py", "suggest", "music", "--avoid", "Cold Funk", "--shortlist", "3")
    assert "Cold Funk" not in options
    assert sum(" | " in row for row in options.splitlines()) == 3
    assert "Garage Baker" in cli("sound.py", "suggest", "music", "--match", "breakbeat")
    assert "kv-pool" not in cli("sound.py", "suggest", "music", "Arena")
    music = json.loads((root / SKILL.name / "references" / "catalog.json").read_text(encoding="utf-8"))
    pages = [row["source"] for row in music["music"].values()]
    assert len(set(pages)) == len(pages) >= 59
    assert "Ketsa.uk" in cli("sound.py", "suggest", "music", "Funk Trunk")
    assert len(music["fx"]) >= 40
    used = root / "earlier credits.md"
    used.write_text("[Previous](" + music["music"]["Clockwork"]["source"] + ")\n", encoding="utf-8")
    picks = ["sound.py", "suggest", "music", "--prefer", "chilled mechanical plucked", "--shortlist", "1"]
    assert "Clockwork | Soularflair" in cli(*picks)
    assert "Clockwork | Soularflair" not in cli(*picks, "--used", used)
    assert "Bicycle bell | ChemiCatz" in cli("sound.py", "suggest", "fx", "--match", "bicycle bell")
    ink = motion.imprint([[(10, .5, 3.5, 1), (20, 100.5, 3.5, 1)]], (102, 8))
    assert np.isclose(ink.first[3, 50], 14.9)
    assert ink.at(14.85)[0][3, 50] == 0 and ink.at(14.95)[0][3, 50] == 1
    assert not ink.at(30, wet=1)[1].any()

    assert not lt.font_report(font).blocked
    assert lt._classify("Source Serif", b"")[0] == "serif"
    assert lt._classify("Sans Serif", b"")[0] == "sans"
    assert lt._classify("Untitled", b"")[0] == "inspect"
    cli("lettering.py", "--specimen", "proof.png", font)
    assert (root / "proof.png").stat().st_size > 1000
    title = lt.caption(font, "Playback", frame=(1280, 720))
    assert np.allclose(title.anchor(), (640, 360), atol=0.01)
    assert title.fits((128, 65, 1152, 655))
    for label in ("One\nTwo", "Over the edge " * 24):
        try:
            lt.caption(font, label)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected caption layout")
    run = lt.shape(font, "OPEN SOON").place(120, 640, 360, align=0.5, center_ink=True)
    assert run.fits((0, 0, 1280, 720))
    letter = run.select("O", 1)
    assert letter.start == 6 and not letter.trace(0.1, 0.3).isEmpty()
    window = letter.opening()
    assert window.width > 0 and not letter.path.contains(*window.center)
    texture = letter.field(resolution=160)
    assert texture.at(*window.center) > 0 and texture.data.min() < 0
    assert st.handoff(lambda t: [(1, 2)], lambda t: [(1, 2)], 1)["max_px"] == 0

    print("Checking kinetic type, shape landmarks, leading edges and final centering")
    for t in range(72):
        change = motion.exchange(t, (4, 30, 55), 70, 166, clearance=8)
        line = motion.row([title, change.width, run], 960, [20, 25], safe=(80, 1840))
        assert np.isclose(line[0].left + line[-1].right, 1920)
        assert np.isclose(line[0].dx + title.ink[0], line[0].left)
        assert change.new == (t >= 30)
        assert line[1].width >= (166 if change.new else 70) - 1e-6
    edge = motion.Polyline([(0, 0), (3, 4), (9, 4)])
    assert np.isclose(edge.length, 11)
    assert np.allclose(edge.at([5, 11]), [(3, 4), (9, 4)])
    assert np.allclose(edge.pose(9, 3, offset=-1), [7, 3, 0])
    loop = motion.Polyline([(0, 0), (8, 0), (8, 8), (0, 8)], closed=True)
    assert np.allclose(loop.pose([-32, 0, 32], 2), [0, 0, -np.pi / 4])
    bounds = np.asarray(st.Pose().corners((0, 0, 12, 8)))
    copies = bounds + np.array([(12, 0), (15, 12), (10, 4)])[:, None]
    assert np.allclose(motion.quad_gap(bounds, copies), [0, 5, -2])
    assert np.allclose(motion.quad_gap(copies, bounds[::-1]), [0, 5, -2])
    label = [(0, 0), (12, 0), (12, 8), (0, 8)]
    window = [(0, 0), (0, 10), (10, 10), (10, 2), (7, 0)]
    pins = [(0, 0), (1, 4), (2, 2), (3, 1)]
    shape = motion.contour(label, window, pins=pins, spacing=0.7)
    assert np.allclose(shape.start[list(shape.pins)], label)
    assert np.allclose(shape.stop[list(shape.pins)], np.array(window)[[0, 4, 2, 1]])
    assert np.isclose(motion.area(shape.at(0)), motion.area(label))
    assert np.isclose(motion.area(shape.at(1)), -motion.area(window))
    assert motion.area(shape.at(motion.sweep(1, shape.arc() + 0.6, 0.9))) > 60
    assert motion.center_mark([(10, 10, 20, 25), (24, 10, 50, 30)], (100, 100)) == (20, 30)
    for t in (0, 0.5, 1):
        fill, edge = motion.ridge(np.arange(100).reshape(10, 10), t, band=2)
        assert np.all(edge <= fill)
        assert bool(edge.any()) == (t == 0.5)
    stamp = np.zeros((90, 160, 3), np.uint8)
    stamp[32:58, 60:100] = 255
    assert study.signature(stamp)["offset_percent"] == [0, 0]
    motion_samples = [{"previous": i, "frame": i + 1, "ratio": 1.03} for i in range(4)]
    assert study.runs(motion_samples)[0]["last"] == 4

    # A thin title travels 125 pixels per frame. Keep the exposed samples under two pixels apart.
    assert st.sample_count(lambda t: [(7500 * t, 0)], 1, shutter=0.36) == 23
    draws = st.raster_passes((1600, 900), (232, 130.5), 0.67)
    assert len(draws) == 2 and draws[0][0] < draws[1][0] < 1600
    assert abs(np.prod([1 - a for w, h, a in draws]) - 0.33) < 1e-8
    assert st.raster_passes((800, 600), (0, 90)) == ()

    y, x = np.indices((24, 39))
    alpha = np.clip((16 - np.hypot(x - 18, y - 10)) / 3, 0, 1).astype("float32")
    gate = st.reveal_mask(alpha, x, cell=(4, 3), jitter=0.18, seed=2)
    assert not gate(0).any() and np.array_equal(gate(1), alpha)
    assert np.all(gate(0.25) <= gate(0.4)) and np.all(gate(0.4) <= alpha)

    # Synthetic signals isolate subframe motion and the stereo master from all external media.
    print("Checking the encoded movie and frame player")

    def scene(t, frame):
        rgb = np.full((90, 160, 3), (246, 245, 242), np.uint8)
        x = int(10 + t * 65)
        rgb[6:84, x : x + 7] = (32, 90, 245)
        return rgb

    picture = root / "picture.mp4"
    movie = root / "test.mp4"
    # Two frames in the last part exercise the x264 reordering delay at a join.
    parts = st.render(
        scene,
        picture,
        2,
        160,
        90,
        60,
        samples=2,
        cache=root / "cache",
        chunk=59,
        inputs=[__file__],
        revision="timestamps",
    )
    assert [b - a for a, b, _ in parts] == [59, 59, 2]
    clocks = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "packet=pts,dts",
                "-of",
                "json",
                str(picture),
            ]
        )
    )["packets"]
    assert sorted(p["pts"] for p in clocks) == [p["dts"] - clocks[0]["dts"] for p in clocks]
    times = np.arange(st.RATE * 2) / st.RATE
    stereo = 0.1 * np.sin(2 * np.pi * times[:, None] * np.array([[330.0, 440.0]]))
    click = root / "switch.wav"
    dry = np.zeros((4800, 2), dtype="<i2")
    dry[1200, :] = [29000, -23000]
    with wave.open(str(click), "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(st.RATE)
        stream.writeframes(dry.tobytes())
    # The monitor shows the arithmetic fold-down at the source rate.
    peaks = review.audio_curve(click, 6, 60)
    assert abs(peaks[1] - 20 * np.log10(3000 / 32768)) < 1e-5
    assert peaks[0] == -100 and peaks[2] == -100
    take = st.Cue(click, 60, 3, 0, 0.1, -8, "Switch")
    assert take.contact()["peak_ms"] == 22
    tuned = take.at_peak()
    assert tuned.contact()["peak_ms"] == 0 and take.hit_ms == 3
    dry[1920, :] = dry[1200, :]
    assert st.contact(dry, 0.025)["status"] == "multiple"
    st.finish(picture, movie, 2, 60, stereo, [tuned])
    levels = st.audition([(movie, 0.05), (movie, 0.40)], root / "listen.wav", seconds=1.4)
    assert levels[0]["target_lufs"] == levels[1]["target_lufs"]
    assert abs(levels[1]["at_s"] - 1.9) < 1e-6
    plan = [
        {"frame": 0, "kind": "product", "label": "Source", "sample": 7},
        {"frame": 55, "kind": "action", "label": "Cut", "feature": "Align", "sample": 60},
        {"frame": 68, "kind": "result", "label": "Aligned"},
        {"frame": 94, "kind": "brand", "label": "Signature"},
    ]
    (root / "edit.json").write_text(json.dumps(plan), encoding="utf-8")
    cli(
        "review.py",
        movie,
        "--fps",
        "60",
        "--seconds",
        "2",
        "--size",
        "160x90",
        "--web",
        "--strict-cadence",
        "--frame",
        "64",
        "--html",
        "--edit",
        "edit.json",
        "--out",
        "test.review",
    )
    report = json.loads((root / "test.review" / "report.json").read_text(encoding="utf-8"))
    assert report["frames"] == 120 and not report["errors"]
    # A correct VUI can mask a conflicting MP4 nclx in ffprobe's merged stream.
    tags = json.loads(cli("review.py", movie, "--color-only"))
    assert not tags["errors"] and tags["stream"]["color_space"] == "bt709"
    for side in ("container", "first_avc"):
        assert report["headers"][side] == tags[side]
    if tags["container"].get("colour_primaries") == 1:
        mark = b"colrnclx\x00\x01\x00\x01\x00\x01"
        data = movie.read_bytes()
        assert data.count(mark) == 1
        conflict = root / "mismatched container.mp4"
        conflict.write_bytes(data.replace(mark, b"colrnclx\x00\x02\x00\x02\x00\x01"))
        try:
            cli("review.py", conflict, "--color-only")
        except subprocess.CalledProcessError as e:
            result = json.loads(e.output)
            assert result["container"]["transfer_characteristics"] == 2
            assert any("container" in msg for msg in result["errors"])
        else:
            raise AssertionError("A contradictory color box escaped the web proof.")
        assert not conflict.with_suffix(".review").exists()
    assert report["edit"]["features"] == ["Align"]
    assert report["edit"]["product_frames"] == 94
    assert report["edit"]["away_intervals"] == [[94, 120]]
    assert report["sheets"][1]["frames_in_reading_order"] == [7, 60, 80, 106]
    assert (root / "test.review" / "edit-01.png").exists()
    assert not any("reading_rows" in s for s in report["sheets"])
    # The first line holds beyond the end of the second. Its final
    # pictures arrive last in decode order, in the first sheet row.
    letters = json.loads(json.dumps(plan))
    letters[0].update(readable=0, read_until=120, line="Hold")
    letters[1].update(readable=59, read_until=60, line="Slide")
    lines_path = root / "overlap.json"
    lines_path.write_text(json.dumps(letters), encoding="utf-8")
    mapped = review.edit_plan(lines_path, 120, 60, launch=True)
    words_dir = root / "boundaries"
    words_dir.mkdir()
    sheets = review.picture_sheets(movie, words_dir, 120, 16 / 9, [], 160, 1, edit=mapped)
    s = next(row for row in sheets if "reading_rows" in row)
    assert s["reading_rows"] == [0, 1] and s["cols"] == 5
    assert s["frames_in_reading_order"] == [0, 0, 59, 119, 119, 58, 59, 59, 59, 60]
    tile = (words_dir / s["file"]).read_bytes()
    assert tile.startswith(b"\x89PNG") and int.from_bytes(tile[20:24], "big") == 188
    assert report["audio"]["channels"] == 2 and report["audio"]["rate"] == "48000"
    assert (root / "test.review" / "index.html").stat().st_size > 10000
    report_path = root / "study.json"
    cli("study.py", movie, "--tracking", "off", "--out", report_path)
    sample = json.loads(report_path.read_text(encoding="utf-8"))[0]
    assert sample["frames"] == 120 and sample["scale_runs"] is None
    assert len(sample["samples"]) == 19

    # An event moves later in the second cut. Its time zero must still line
    # up with the first cut, including on all steps that hold the slower clip.
    slower = root / "second cut.mp4"
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-threads", "1",
        "-i", str(movie), "-an", "-filter_threads", "1",
        "-vf", "fps=30,scale=160:90", "-c:v", "libx264", "-threads:v", "1",
        "-video_track_timescale", "60000", str(slower)
    ], check=True)
    initial = root / "first impression"
    cli("study.py", movie, slower, "--first-look", "--out", initial)
    summary = (initial / "times.json").read_text(encoding="utf-8")
    assert str(root) not in summary and ".mp4" not in summary
    looks = json.loads(summary)
    assert [a["frames"] for a in looks] == [120, 60]
    for i, record in enumerate(looks, start=1):
        assert record["number"] == i and abs(record["split"] - 2 / 3) < 1e-6
        intro, body = record["sheets"]
        assert intro["file"] == f"{i:02}-open.png" and body["file"] == f"{i:02}-rest.png"
        assert len(intro["frames"]) == 16 and len(body["frames"]) == 25
        assert max(intro["frames"]) < min(body["frames"])
        for sheet in (intro, body):
            assert (initial / sheet["file"]).read_bytes().startswith(b"\x89PNG")
            assert sheet["seconds"] == sorted(sheet["seconds"])
    assert looks[0]["sheets"][0]["frames"][:4] == [1, 3, 6, 8]

    windows = root / "two times"
    cli("study.py", movie, slower, "--pair", "54", "36", "--before", ".1",
        "--after", ".2", "--sound", "--out", windows)
    study_file = windows / "pair.json"
    before = study_file.read_bytes()
    pair = json.loads(before)
    assert pair["start_us"] == -100000 and pair["stop_us"] == 200000
    assert pair["anchor"] == 6 and len(pair["steps"]) == 18
    assert pair["steps"][6]["us"] == 0
    assert [s["a"]["frame"] for s in pair["steps"]] == list(range(48, 66))
    assert [s["b"]["frame"] for s in pair["steps"]] == [33 + i // 2 for i in range(18)]
    assert [s["b"]["held"] for s in pair["steps"]] == [i % 2 == 1 for i in range(18)]
    for s in pair["steps"]:
        assert (windows / s["sheet"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert "peak_dbfs" in s["a"] and "peak_dbfs" not in s["b"]
    assert pair["tracks"]["b"]["audio"] is None
    with wave.open(str(windows / "a.wav"), "rb") as f:
        assert (f.getframerate(), f.getnchannels(), f.getnframes()) == (48000, 2, 14400)
    page = (windows / "index.html").read_text(encoding="utf-8")
    assert "/*PAIR*/" not in page and "second cut.mp4" in page
    assert str(root).replace("\\", "/") not in page.replace("\\", "/")
    try:
        study.pair([movie, slower], (54, 36), windows)
    except FileExistsError:
        pass
    else:
        raise AssertionError("A previous comparison could be overwritten.")
    assert study_file.read_bytes() == before

    plan[0]["motion"] = "push"
    plan[1]["motion"] = "pull"
    plan[1]["carry"] = "cut line"
    plan[-1]["readable"] = 96
    (root / "edit.json").write_text(json.dumps(plan), encoding="utf-8")
    direction = review.edit_plan(root / "edit.json", 120, 60, launch=True)
    assert direction["mode"] == "launch" and len(direction["questions"]) == 2
    assert direction["beats"][-1]["read_frames"] == 24

    # A moving image can arrive between two words while both stay legible.
    plan[1].update(kind="copy", readable=60, read_until=92)
    edit_file = root / "edit.json"

    def read_check():
        edit_file.write_text(json.dumps(plan), encoding="utf-8")
        return review.edit_plan(edit_file, 120, 60, launch=True)

    check = read_check()
    phrase = check["beats"][1]
    assert phrase["read_frames"] == 32 and phrase["stop"] == 68
    assert phrase["read_seconds"] == 0.5333
    assert 60 not in [f for f, _ in check["questions"]]
    plan[1]["read_until"] = 65
    assert 60 in [f for f, _ in read_check()["questions"]]
    for wrong in (True, 60, 59, 120.5, 121):
        plan[1]["read_until"] = wrong
        try:
            read_check()
        except ValueError as ex:
            assert "read_until" in str(ex)
        else:
            raise AssertionError(wrong)
    plan[1]["read_until"] = 120
    assert read_check()["beats"][1]["read_frames"] == 60
    del plan[1]["readable"]
    try:
        read_check()
    except ValueError as ex:
        assert "read_until" in str(ex)
    else:
        raise AssertionError("A reading interval requires a start")
    print("Checked 120 progressive frames, stereo AAC and the local player.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, help="Local sans face for the typography checks")
    parser.add_argument("--pack", type=Path, help="Save the verified skill ZIP at a new path")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Tests require Python assertions. Remove -O or PYTHONOPTIMIZE.")
    with tempfile.TemporaryDirectory(prefix="studio-") as directory:
        root = Path(directory)
        archive = root / "cinetic-studio.zip"
        bundle(archive)
        with zipfile.ZipFile(archive) as z:
            z.extractall(root)
        exercise(root, example_font(args.font))
        if args.pack:
            with args.pack.open("xb") as output, archive.open("rb") as source:
                shutil.copyfileobj(source, output)
            print(args.pack, hashlib.sha256(args.pack.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
