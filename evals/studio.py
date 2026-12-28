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
    "assets/effects.html",
    "assets/listen.html",
    "assets/pair.html",
    "assets/phrasing.html",
    "assets/review.html",
    "assets/script.html",
    "assets/sequence.html",
    "assets/studies.html",
    "references/catalog.json",
    "references/directing.md",
    "references/effects.md",
    "references/graphic-tools.md",
    "references/launch.md",
    "references/motion-design.md",
    "references/tools.md",
    "references/type-and-vfx.md",
    "scripts/canvas_movie.py",
    "scripts/footage.py",
    "scripts/fx.py",
    "scripts/fx_preview.py",
    "scripts/graphic.py",
    "scripts/graphic_study.py",
    "scripts/kinetic.py",
    "scripts/launch_study.py",
    "scripts/lettering.py",
    "scripts/listen.py",
    "scripts/motion.py",
    "scripts/reflow.py",
    "scripts/review.py",
    "scripts/rhythm.py",
    "scripts/sound.py",
    "scripts/stage.py",
    "scripts/study.py",
    "scripts/tempo.py",
)


def bundle(archive):
    """Package the skill with one root and an explicit allowlist."""
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as out:
        for name in sorted(FILES):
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
                    if "#" in link:
                        heads = re.findall(r"^#+ (.+?) *$", target.read_text("utf8"), re.MULTILINE)
                        ids = [re.sub(r"[^\w\- ]", "", s.casefold()).replace(" ", "-") for s in heads]
                        assert ids.count(link.split("#", 1)[1]) == 1, link
            spec = zipfile.ZipInfo(f"{SKILL.name}/{name}", date_time=(2026, 12, 15, 0, 0, 0))
            spec.create_system = 3
            spec.external_attr = 0o100644 << 16
            out.writestr(spec, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as check:
        assert check.testzip() is None
        for name in FILES:
            assert check.read(f"{SKILL.name}/{name}") == (SKILL / name).read_bytes()


def moving_subject(st, click, root):
    """Check mixed-width rows and the same contact before and after a moving balance."""
    from dataclasses import replace
    from fractions import Fraction

    import numpy as np

    row = [(5, 19), (10, 22), (36, 40)]
    assert st.row_offsets(row, 3) == (-6, 6, 0)
    assert st.row_offsets(row, 3, limits=(0, 40)) == (-5, 7, 0)
    assert st.row_offsets(row, 3, center=20) == (-3, 9, -2)
    assert st.row_offsets([(0, 4), (7, 12)], 3) == (0, 0)
    assert st.row_offsets([], 3) == ()
    assert st.row_offsets([(-9, 4)], 10, limits=(0, 13)) == (9,)
    np.testing.assert_allclose(
        st.row_offsets([(0, .1), (0, .2)], 0, limits=(0, .3), center=.15), (0, .1)
    )
    # The same sequence can be scrubbed backwards. Each solve starts from design
    # positions. The previous frame never enters the next one.
    for t in np.arange(0, 31, .25):
        widths = np.array([36, 60, 53, 65, 57, 48, 39], dtype=float)
        left = 217 + np.arange(-3, 4) * 78 * np.sin(.085 * t) - widths / 2
        boxes = np.stack([left, left + widths], axis=1)
        for center in (None, 240):
            dx = st.row_offsets(boxes, 9, limits=(12, 468), center=center)
            settled = boxes + np.array(dx)[:, None]
            gaps = settled[1:, 0] - settled[:-1, 1]
            assert min(gaps) >= 9 - 1e-8 and settled.min() >= 12 - 1e-8
            assert settled.max() <= 468 + 1e-8
            np.testing.assert_allclose(np.diff(settled, axis=1)[:, 0], widths)
            if center is not None:
                np.testing.assert_allclose(gaps, 9)
                assert abs((settled.max() + settled.min()) / 2 - center) < 1e-8

    cue = st.Cue(click, 60, 3, 0, .1, -8, "Switch", pan=.25)
    moving = cue.follow([(59.5, 0), (60, 100), (61, 110)], 100, reach=.6)
    assert cue.pan == .25 and not cue.pan_keys
    assert moving.pan == 0 and moving.pan_keys[-1] == (61, .6)
    assert moving.at_peak(fps=48).contact(fps=48)["peak_ms"] == 0
    assert replace(cue, pan_keys=[]).pan_keys == ()
    # Compare against a separately sampled continuous signal, including
    # fractional deliveries, reversed audio, resampling, a clipped head and
    # both constant end positions.
    tone = root / "moving.wav"
    samples = np.arange(12000) / st.RATE
    y = np.tile((.41 * np.sin(2 * np.pi * 306 * samples))[:, None], (1, 2))
    with wave.open(str(tone), "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(st.RATE)
        stream.writeframes((y * 32767).astype("<i2").tobytes())
    for fps, reverse, speed in ((24, True, 1.5), (Fraction(30000, 1001), False, .75), (60, False, 1)):
        f = float(fps)
        src = st.Cue(tone, 1, 81, .02, .2, -11, reverse=reverse, speed=speed)
        base, contact = src.sound(fps=fps)
        tracked = src.follow([(.5, -12), (1.5, 235)], 200, reach=.7)
        take, at = tracked.sound(fps=fps)
        assert at == contact
        j = round(contact * st.RATE)
        q = np.clip((np.arange(len(base)) - j) * f / st.RATE, -.5, .5) * 1.4
        expected = base * np.sqrt(np.column_stack((1 - q, 1 + q)))
        np.testing.assert_allclose(take, expected, atol=1e-7)
        np.testing.assert_allclose(np.sum(take**2, axis=1), np.sum(base**2, axis=1), atol=1e-7)
        assert np.array_equal(base[j], take[j])
        bed = np.full((st.RATE, 2), .01, dtype="f4")
        change = st.mix_audio(1, fps, bed, [tracked]) - st.mix_audio(1, fps, bed)
        origin = round(st.RATE * (1 / f - contact))
        assert origin < 0
        np.testing.assert_allclose(change[:len(take)+origin], take[-origin:], atol=1e-7)

    for invalid in (
        lambda: st.row_offsets(row, -1),
        lambda: st.row_offsets(row, 3, limits=(2, 37)),
        lambda: st.row_offsets(row, 3, limits=(0, 40), center=25),
        lambda: st.row_offsets([(2, 2)], 0),
        lambda: st.row_offsets([(0, np.inf)], 0),
        lambda: st.row_offsets(row, 0, center=np.nan),
        lambda: cue.follow([], 100),
        lambda: cue.follow([(0, 2)], 0),
        lambda: cue.follow([(0, np.nan)], 100),
        lambda: cue.follow([(1.5, 3), (1.5, 9)], 100),
        lambda: cue.follow([(60, 3), (59, 9)], 100),
        lambda: cue.follow([(60, 3)], 100, reach=1.1),
        lambda: replace(cue, pan_keys=[(10, .1)]),
        lambda: moving.sound(fps=0),
    ):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError("Invalid projected row or pan path was accepted")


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


def check_motion_tools(root, cli):
    import numpy as np
    import tempo

    print("Checking the motion meter across presentation rates and a protected tail")
    for rate in (24, 30, 60):
        pts = np.arange(rate * 4) / rate
        pics = [np.full((8, 12, 3), 255 if t >= 1.5 else 0, np.uint8) for t in pts]
        s = tempo.samples(iter(pics), pts, 4)
        assert [x["t"] for x in s if x["area"]] == [1.5, 1.6]
        r = tempo.summarize(s, 4, tail=1)
        assert r["quiet_runs"][0]["start"] == 0
        assert r["quiet_runs"][0]["end"] == 1.4
        assert r["strongest"]["peak_area"] == 1 and r["median_area"] == 0
        assert all(x["end"] < 3 for x in r["inspect"])
    try:
        tempo.samples(iter(pics[:-1]), pts, 4)
    except ValueError:
        pass
    else:
        raise AssertionError("A missing decoded picture must be reported")

    try:
        import cv2
    except ImportError:
        print("OpenCV is optional. Install opencv-python-headless to exercise the effect operations.")
        return
    import fx
    import fx_preview

    cv2.setNumThreads(1)
    print("Checking coverage, registration, transparent edges and seeded transfers")
    rng = np.random.default_rng(42)
    alpha = np.zeros((57, 91), np.float32)
    alpha[2:25, 30:65] = 1
    alpha[5:13, 35:59] = 0
    target = np.flipud(alpha)
    dots = fx.Halftone(fx.Front.from_mask(alpha), cell=8)
    assert not dots.at(0).any() and np.all(dots.at(1) == 1)
    assert np.all(dots.at(.4, protect=alpha) <= dots.at(.5, protect=alpha))
    front = fx.Front.from_mask(alpha, cell=6, jitter=.19, seed=3)
    tr = fx.Transfer(alpha, target, bend=(3, -2), spread=1.5, seed=41)
    assert np.array_equal(tr.at(0), alpha) and np.array_equal(tr.at(1), target)
    mid = tr.at(.46)
    assert 0 <= mid.min() < mid.max() <= 1
    assert np.array_equal(mid, tr.at(.46))
    assert np.array_equal(tr.points(.2), fx.Transfer(alpha, target, bend=(3, -2),
                                                   spread=1.5, seed=41).points(.2))
    cover0 = np.zeros_like(alpha)
    for t in np.linspace(0, 1, 21):
        cover, rim = front.at(float(t), width=.07)
        assert np.all(cover >= cover0) and rim.min() >= 0 and rim.max() <= 1
        if t in (0, 1):
            assert not rim.any() and np.all(cover == t)
        cover0 = cover

    for channels in (3, 4):
        a, b = rng.integers(0, 256, (2, *alpha.shape, channels), dtype="uint8")
        if channels == 4:
            for image in (a, b):
                image[..., :3] = np.minimum(image[..., :3], image[..., 3:])
        saved = a.copy()
        for op in (fx.coarse_cut, fx.split, lambda x, y, t: fx.split(x, y, t, axis="y"),
                   lambda x, y, t: fx.bands(x, y, t, cuts=[13, 20], direction=[1, -1, 1], blur=9),
                   lambda x, y, t: fx.bands(x, y, t, cuts=[1, 89], axis="y"),
                   lambda x, y, t: front.cut(x, y, t, ink=x, width=.06)):
            for t in (-1, 0, .34, .42, .65, 1, 1.2):
                out = op(a, b, t)
                assert out.shape == a.shape and out.dtype == a.dtype
                assert not np.shares_memory(a, out) and not np.shares_memory(b, out)
                if t <= 0 or t >= 1:
                    assert np.array_equal(out, b if t >= 1 else a)
                if channels == 4:
                    assert (out[..., :3] <= out[..., 3:]).all()
        assert np.array_equal(a, fx.split(a, b, 1e-6))
        assert np.array_equal(a, fx.rack(a, 1))
        assert np.array_equal(a, saved)
        assert np.array_equal(fx.matte(a, b, alpha)[alpha == 0], a[alpha == 0])
    # The coarsest grid cuts on a single frame without crossfading two pictures.
    a = np.zeros((49, 61, 3), np.uint8)
    b = 255 - a
    assert not fx.coarse_cut(a, b, .499, peak=.5).any()
    assert np.array_equal(fx.coarse_cut(a, b, .5, peak=.5), b)
    assert np.array_equal(fx.spill(a, a[..., 0], (42, 0, 99)), a)
    src = np.zeros((9, 7, 4), np.uint8)
    src[:3, -1] = (120, 0, 60, 128)
    assert np.array_equal(fx.stamp(a, src, (11.5, 9.5)), fx.over(a, src, (8, 5)))
    assert np.array_equal(fx.stamp(a, src, (-60, 20)), a)
    assert fx.over(a, src, (-6, -2))[0, 0].tolist() == [120, 0, 60]
    make = fx_preview.plates(160)
    for case in fx_preview.CASES:
        frame = make(case, 41)
        assert frame.shape == (90, 160, 3) and frame.dtype == np.uint8
        assert np.array_equal(frame, make(case, 41))
    path = root / "moving shape.mp4"
    cli("fx_preview.py", "--width", "160", "--case", "front", "--movie", path)
    assert tempo.analyze(path, tail=.1)["frames"] == fx_preview.FRAMES
    gallery = root / "print edge.html"
    cli("fx_preview.py", "--width", "160", "--case", "halftone", "--html", gallery)
    raw = gallery.read_text(encoding="utf-8").split('id="reel" type="application/json">')[1]
    row, = json.loads(raw.partition("</script>")[0])
    assert (row["name"], row["width"], row["height"]) == ("halftone", 160, 90)
    assert len(row["poses"]) == fx_preview.FRAMES
    assert row["poses"][0] == 0 and row["poses"][-1] // 16 == len(row["sheets"]) - 1
    assert all(url.startswith("data:image/webp;base64,") for url in row["sheets"])


def exercise(root, font):
    import numpy as np

    scripts = root / SKILL.name / "scripts"
    sys.path.insert(0, str(scripts))
    import footage as ft
    import graphic as gr
    import kinetic as kt
    import lettering as lt
    import listen
    import motion
    import reflow
    import review
    import rhythm
    import skia as sk
    import stage as st
    import study

    def cli(script, *args):
        return subprocess.check_output(
            [sys.executable, "-X", "utf8", "-B", scripts / script, *args], cwd=root, encoding="utf-8"
        )

    check_motion_tools(root, cli)
    print("Checking a collection against a protected line")
    mask = np.ones((270, 480), dtype=bool)
    mask[96:174, 90:390] = False
    dest = reflow.sites(mask, 12, radius=18, gap=4)
    start = np.array([(x, y) for y in (18, 252) for x in range(40, 480, 80)])
    order = reflow.assign(start, dest, pins=[(0, 8)])
    path = reflow.Routes(start, dest[order], protect=(100, 106, 380, 164), pad=24)
    assert np.array_equal(path.at(1)[0], dest[8])
    assert not reflow.encounters(dest, dest, 18)
    for t in np.linspace(0, 1, 100):
        p = path.at(t)
        assert np.all(np.any(np.abs(p - [240, 135]) >= [158, 47], axis=1))
    print("Drawing the silent graphic study from the extracted skill")
    board = root / "comparison sheet.png"
    cli("graphic_study.py", "--font", font, "--sheet", board)
    assert board.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    print("Drawing the launch from the extracted skill")
    launch = root / "launch sheet.png"
    cli("launch_study.py", "--font", font, "--sheet", launch)
    film = sk.Image.MakeFromEncoded(launch.read_bytes())
    assert film and (film.width(), film.height()) == (1296, 736)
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
    print("Checking the placement and changing emphasis of a single reading line")
    variants = kt.alternates(font, ["Read the", "Read the label", "Read the page", "Read the proof"],
                             prefix="Read the", tracking=-.01)
    common = [l.select("Read the") for l in variants]
    assert len({l.baseline for l in variants}) == 1
    assert all(np.allclose(l.ink, common[0].ink) for l in common)
    center = (min(l.ink[0] for l in variants) + max(l.ink[2] for l in variants)) / 2
    assert abs(center - 960) < .02
    for v in kt.alternates(font, ["Label", "Page"], frame=(1280, 720)):
        assert abs(v.anchor()[0] - 640) < .02
    assert groups.read(-.01, (0, 20, 40), half=2) == ()
    placed = groups.read(20, (0, 20, 40), half=2, offset=(8, 15))
    assert len(placed) == 2 and placed[0].box == groups.parts[0].ink
    assert placed[1].dy == 15 and placed[1].remaining == 1
    assert np.isclose(placed[1].box[0], placed[1].ink.ink[0] + 8)
    halfway = groups.read(22, (0, 20, 40), half=2, offset=(8, 15))[-1]
    assert .49 < halfway.remaining < .50
    for part in placed:
        part.draw(canvas, 0xFF202223, start_color=0xFF72415D, blur=2)
    timing = {"starts": (0, 20, 40), "half": 2.1, "balance": True, "lead": 3}
    assert abs(sum(groups.read(16, **timing)[0].box[::2]) / 2 - 960) < .02
    for f in (20, 20.25, 40, 41, 46, 60):
        read = groups.read(f, **timing)
        assert len({p.dx for p in read}) == 1 and not any(p.dy for p in read)
    canvas.clear(0)
    for part in read:
        assert part.dx == part.dy == part.remaining == 0
        part.draw(canvas, 0xFF202223, start_color=0xFF72415D, blur=2)
    assert np.abs(frame.makeImageSnapshot().toarray().astype(float) - reference).mean() < .1
    for rejected in (lambda: kt.alternates(font, ["a", "b"], prefix="a"),
                     lambda: kt.alternates(font, ["First", "Second\nline"]),
                     lambda: kt.alternates(font, ["x", "y"], center=(.99, .5)),
                     lambda: groups.read(10, (10, 0, 35), half=2),
                     lambda: groups.read(10, (0, 20, 40), half=0),
                     lambda: groups.read(10, (0, 20, 40), half=3, lead=2)):
        try:
            rejected()
        except ValueError:
            continue
        raise AssertionError("Invalid reading input did not raise")
    # A one-pixel luma reversal cancels itself when two neighboring strokes mix.
    stripe = np.zeros((6, 12, 3), np.uint8)
    stripe[:, ::2] = 255
    footprint = np.ones(stripe.shape[:2])
    coverage, change = kt.ink_change(footprint, stripe, 255 - stripe, scale=.5)
    assert coverage.shape == (3, 6) and coverage.min() == 1 and np.abs(change).max() < .001
    _, change = kt.ink_change(footprint, stripe, 255 - stripe)
    assert change[0, 0] > 254.9 and change[0, 1] < -254.9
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
        {"frame": 0, "kind": "copy", "label": "Opening", "line": "Listen to this", "readable": 5, "read_until": 61},
        {"frame": 40, "kind": "effect", "label": "Wipe", "line": "Listen to this again", "readable": 53,
             "read_until": 120, "role": "proof"},
        {"frame": 120, "kind": "brand", "label": "End", "readable": 121}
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
    for name in ("listen.py", "sound.py", "rhythm.py", "lettering.py", "review.py", "study.py"):
        assert "usage" in cli(name, "--help").lower()
    options = cli("sound.py", "suggest", "music", "--avoid", "Cold Funk", "--shortlist", "3")
    assert "Cold Funk" not in options
    assert sum(" | " in row for row in options.splitlines()) == 3
    assert "Garage Baker" in cli("sound.py", "suggest", "music", "--match", "breakbeat")
    assert "kv-pool" not in cli("sound.py", "suggest", "music", "Arena")
    music = json.loads((root / SKILL.name / "references" / "catalog.json").read_text(encoding="utf-8"))
    pages = [row["source"] for row in music["music"].values()]
    assert len(set(pages)) == len(pages) >= 70
    assert "Ketsa.uk" in cli("sound.py", "suggest", "music", "Funk Trunk")
    assert len(music["fx"]) >= 57
    assert "Kimiko Ishizaka" in cli("sound.py", "suggest", "music", "--match", "piano canon")
    assert "DenisChardonnet" in cli("sound.py", "suggest", "fx", "Great Page that Turns 1")
    assert "Musopen String Quartet" in cli("sound.py", "suggest", "music", "--match", "pizzicato Borodin")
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
    selected = root / "selected.mp4"
    frozen = [(i, j, next((root / "cache").glob(f"*/{i}-{j}-*.mp4"))) for i, j, _ in parts]
    assert st.stitch(frozen, selected, fps=60) == 120
    with ft.clip(selected, 2, 118, folder=root) as take:
        assert all(take.index(n / 60) == n + 2 for n in range(116))
        assert take.at(-.5) is take[2] and take.at(2) is take[117]
        # Crossing an edit by timestamp still picks the right moving stripe.
        stripe = gr.rgb(take.at(57 / 60))[47, 76]
        assert stripe[0] < 110 and stripe[2] > 170
        surface = sk.Surface(160, 90)
        c = surface.getCanvas()
        frame = take[96]
        ft.fill(c, frame, sk.Path().addRect(sk.Rect.MakeWH(160, 90)))
        assert np.array_equal(gr.rgb(frame), gr.rgb(surface.makeImageSnapshot()))
        gr.cover(c, np.ones((1, 1)), 0xFF5511CC, (0, 0, 160, 90))
        assert gr.rgb(surface.makeImageSnapshot())[45, 80].tolist() == [85, 17, 204]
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
    moving_subject(st, click, root)
    assert tuned.contact()["peak_ms"] == 0 and take.hit_ms == 3
    dry[1920, :] = dry[1200, :]
    assert st.contact(dry, 0.025)["status"] == "multiple"
    info = st.finish(picture, movie, 2, 60, stereo, [tuned])
    assert info["true_peak_dbtp"] == listen.meter(movie)["peak"] <= -1.
    levels = st.audition([(movie, 0.05), (movie, 0.40)], root / "listen.wav", seconds=1.4)
    assert levels[0]["target_lufs"] == levels[1]["target_lufs"]
    assert abs(levels[1]["at_s"] - 1.9) < 1e-6

    print("Checking a delayed mechanical response to the selected frequency band")
    pure = np.sin(2 * np.pi * 1000 * times) * .1
    opposed = np.stack((pure, -pure), axis=1)
    p = rhythm.pressure(opposed, (750, 1250), window_ms=30, start=1)
    assert p.at(.999) == p.at(1) == 0
    assert abs(p.at(1.5) - (20 * np.log10(.1 / 2**.5) + 50) / 30) < .001
    assert rhythm.pressure(opposed, (0, 230)).at(1.5) < 1e-10  # Very small onset leak, then release.
    for z in (.6, 1., 1.65):
        spring = p.flex(8, z)
        v = spring.at([2.4, .87, 1.5, 5.2])
        assert v[1] == 0 and abs(v[3]) < 1e-5 and abs(v[0] - p.at(2.4)) < .001
        assert np.allclose(v, [spring.at(i) for i in [2.4, .87, 1.5, 5.2]])

    print("Checking matched-level playback against a shared picture")
    cues = root / "listen.json"
    cues.write_text(json.dumps([
        {"frame": 90, "action": "Second", "note": "Keep </script> as text."},
        {"frame": 12, "action": "First", "before": .3, "after": .7},
    ]), encoding="utf-8")
    guide = root / "comparison"
    clip = root / "listen.wav"
    cli("listen.py", movie, "--picture", picture, "--compare", "--speaker",
        "--cues", cues, "--out", guide)
    rows = json.loads((guide / "guide.json").read_bytes())
    assert len(rows) == 2 and rows[1]["small"] and not rows[0]["small"]
    assert abs(rows[0]["lufs"] - rows[1]["lufs"]) < .4
    for row in rows:
        assert row["picture"] and row["seconds"] == 2 and row["fps"] == 60
        assert row["cues"][0]["start"] == 0 and row["cues"][1]["end"] == 2
        assert row["peak"] <= -1 and len(row["wave"]) == 120
        assert (guide / row["src"]).is_file()
    text = (guide / "index.html").read_text(encoding="utf-8")
    assert text.count("</script>") == 1 and "/*AUDIO*/" not in text and "Keep </script>" not in text
    assert str(root).replace("\\", "/") not in text.replace("\\", "/")
    foley = root / "effects.wav"
    with wave.open(str(foley), "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(st.RATE)
        stream.writeframes((stereo * 6000).astype("<i2").tobytes())
    assert rhythm.decode(foley, rate=48000, stereo=True).shape == stereo.shape
    cli("listen.py", movie, "--effects", foley, "--cues", cues, "--out", root / "layers")
    entry, = json.loads((root / "layers" / "guide.json").read_bytes())
    layer = entry["effects"]
    assert abs(layer["lufs"] - listen.meter(foley)["lufs"]) < .35
    assert len(layer["wave"]) == len(entry["wave"]) == 120
    cmd = ["ffmpeg", "-v", "error", "-i"]
    opts = ["-map", "0:v:0", "-c", "copy", "-f", "streamhash", "-hash", "sha256", "-"]
    assert subprocess.check_output(cmd + [movie] + opts) == subprocess.check_output(
        cmd + [root / "layers" / layer["src"]] + opts
    )
    original = listen.track(clip, root, "Audio only", "one")
    assert original["src"] == clip.name and not original["picture"]
    for bad in (dict(original, src="//host/path"), dict(original, link="javascript:void(0)"),
                dict(entry, effects=dict(layer, src="//outside"))):
        try:
            listen.page([bad])
        except ValueError:
            pass
        else:
            raise AssertionError("Only local links belong in the listening room")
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
    # The first three flashes cover 4x4 proxy pixels. Forcing 4:5 onto a 9:16
    # grid loses the thin flash that was visible before the portrait fix.
    for w, h, x, y, fw, fh in (
        (192, 108, 96, 20, 8, 8), (108, 192, 20, 96, 8, 8),
        (144, 144, 24, 96, 8, 8), (144, 180, 24, 50, 6, 15),
        (216, 336, 49, 112, 14, 14),
    ):
        def flash(t, frame):
            rgb = np.full((h, w, 3), 32, np.uint8)
            if frame == 2:
                rgb[y : y + fh, x : x + fw] = 224
            return rgb

        clip = root / f"flash-{w}x{h}.mp4"
        # A five-frame movie fits entirely in the 36-tile overview. Leave gaps
        # between samples so a reset of the select counter can shift the strip.
        count = 96 if (w, h) == (192, 108) else 5
        st.render(flash, clip, count / 25, w, h, 25)
        cx, cy = (x + fw / 2) / w, (y + fh / 2) / h
        clips = [(clip, cx, cy)]
        if (w, h) == (192, 108):
            # The first H.264 frame turns the picture, not the MP4 track.
            turned = root / "flash-turned.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(clip), "-c:v", "copy",
                "-bsf:v", "h264_metadata=display_orientation=insert:rotate=90", str(turned),
            ], check=True)
            clips.append((turned, cy, 1 - cx))
        if (w, h) == (108, 192):
            # Still 9:16 on screen, even though the coded frame is wider than tall.
            wide = root / "flash-anamorphic.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(clip),
                "-vf", "scale=216:192,setsar=1/2", "-c:v", "libx264", str(wide),
            ], check=True)
            clips.append((wide, cx, cy))
        if (w, h) == (216, 336):
            # At exactly 3:4, a 7:6 pixel aspect can round the display ratio above the cutoff.
            boundary = root / "flash-3x4.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-i", str(clip),
                "-c:v", "copy", "-aspect", "3:4", str(boundary),
            ], check=True)
            clips.append((boundary, cx, cy))
        for movie_path, u, v in clips:
            expected = [round(u, 3), round(v, 3)]
            cli("review.py", movie_path, "--silent", "--width", "64", "--auto", "--radius", "0")
            folder = movie_path.with_suffix(".review")
            proof = json.loads((folder / "report.json").read_bytes())
            assert proof["inspect"]["local_flashes_xy"] == {"2": expected}, movie_path
            # With radius zero the strip is one decoded frame with a two-pixel border.
            strip = next(s for s in proof["sheets"] if s["center"] == 2)
            image = sk.Image.MakeFromEncoded((folder / strip["file"]).read_bytes())
            pixels = image.toarray()[2:-2, 2:-2]
            assert pixels[int(v * pixels.shape[0]), int(u * pixels.shape[1]), 0] > 120, movie_path

    # Thin rectangles must survive a quarter turn. Smaller patches and held changes stay quiet.
    blank = bytes(72 * 72)
    for w, h in ((3, 6), (6, 3), (3, 5), (5, 3)):
        flash_mask = np.zeros((72, 72), np.uint8)
        flash_mask[:h, :w] = 224
        mid = flash_mask.tobytes()
        expected = [round(w / 144, 3), round(h / 144, 3)] if w * h >= 16 else None
        assert review.local_flash(blank, mid, blank, 72, 72) == expected
        assert review.local_flash(blank, mid, mid, 72, 72) is None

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
    letters[0].update(readable=0, read_until=120, line="Hold", lead="type", join=[0, 7, 100])
    letters[1].update(readable=59, read_until=60, line="Slide", lead="image", join=[58, 59, 60])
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
    seam = next(row for row in sheets if "join_rows" in row)
    assert seam["join_rows"] == [0, 1] and seam["cols"] == 7
    assert seam["frames_in_reading_order"] == [
        0, 3, 6, 7, 8, 54, 100, 58, 58, 58, 59, 60, 60, 60
    ]
    assert (words_dir / seam["file"]).read_bytes().startswith(b"\x89PNG")
    assert report["audio"]["channels"] == 2 and report["audio"]["rate"] == "48000"
    assert (root / "test.review" / "index.html").stat().st_size > 10000
    report_path = root / "study.json"
    pace = root / "pace.json"
    cli("tempo.py", movie, "--out", pace, "--tail", ".35")
    measured = json.loads(pace.read_text(encoding="utf-8"))[0]
    assert measured["frames"] == 120 and len(measured["samples"]) == 18
    assert measured["body_seconds"] == 1.65
    cli("study.py", movie, "--tracking", "off", "--out", report_path)
    sample = json.loads(report_path.read_text(encoding="utf-8"))[0]
    assert sample["frames"] == 120 and sample["scale_runs"] is None
    assert len(sample["samples"]) == 19

    # Examine an isolated dark value and an empty field at a fixed exposure.
    sample_box = np.full((100, 160, 3), 255, np.uint8)
    band = [.35, .35, .66, .72]
    assert study._ink_box(sample_box, band, "dark") == {"box": None}
    sample_box[44:56, 68:92] = 15
    dark = study._ink_box(sample_box, band, "dark")
    assert dark == {"box": [68, 44, 92, 56], "center_pct": [50, 50],
                        "size_pct": [15, 12], "touches_region": False}
    assert study._ink_box(255 - sample_box, band, "light") == dark
    assert study._ink_box(sample_box, [.45, .35, .66, .7], "dark")["touches_region"]
    sheets = root / "step inside"
    cli("study.py", movie, "--every", "2", "--span", "7", "37", "--panel", "all",
        "--region", ".1", ".1", ".9", ".9", "--ink", "dark", "--html", "--out", sheets)
    study_bytes = (sheets / "sequence.json").read_bytes()
    record = json.loads(study_bytes)[0]
    page = (sheets / "index.html").read_text("utf-8")
    assert '"__SEQUENCE__"' not in page and str(root) not in page
    payload = re.search(r'<script type="application/json" id="sources">(.+?)</script>', page)
    assert payload and json.loads(payload[1]) == [record]
    assert abs(record["stop_time"] - 37 / 60) < .00001
    assert list(record["views"]) == ["tl", "tr", "bl", "br"]
    assert record["first"] == 7 and record["stop"] == 37
    assert abs(record["times"][0] - 7 / 60) < .00001
    assert abs(record["times"][-1] - .6) < .00001
    for part in record["views"].values():
        assert part["frames"] == list(range(7, 37, 2)) and part["extra"][-1] == 36
        assert not set(part["frames"]) & set(part["extra"])
        assert len(part["ink"]) == len(part["motion"]) == 30
        w, h = record["preview"]
        assert part["cell"] == [max(136, w) + 4, h + 20]
        zones = part["zones"]
        assert len(zones["inside"]) == len(zones["outside"]) == 30
        assert zones["inside"][0] == zones["outside"][0] == 0
        assert all(7 < frame < 37 for frame in zones["frames"].values())
        assert list(zones["closeups"]) == list(zones["frames"])
        for j, (left, top, stride) in enumerate(zones["closeups"].values()):
            assert 2 * left + 3 * w + 8 == max(136, 3 * w + 8) + 4
            assert top == j * (h + 20) and stride == w + 4
        for sheet in part["sheets"] + part["checks"] + zones["sheets"]:
            assert (sheets / sheet).read_bytes().startswith(b"\x89PNG")
    try:
        study.sequence([movie], sheets, 1)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Previous contact sheets could be overwritten.")
    assert (sheets / "sequence.json").read_bytes() == study_bytes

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
        "--after", ".2", "--views", "full", "br", "--sound", "--out", windows)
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
    import base64
    assert pair["tile"] == 6 and pair["tracks"]["b"]["view"] == "br"
    for side in "ab":
        track = pair["tracks"][side]
        assert track["view"] == ("full" if side == "a" else "br")
        w, h = track["preview"]
        for s in pair["steps"]:
            state = s[side]
            cells = base64.b64decode(track["tiles"].get(str(state["frame"]), ""))
            assert not cells or len(cells) == ((w + 5) // 6) * ((h + 5) // 6)
            assert abs(sum(cells) / (w*h) - state["area"]) <= .0000051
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
