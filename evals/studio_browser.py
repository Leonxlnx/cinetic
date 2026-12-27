"""Optional browser regression checks for offline Studio pages.

Run python evals/studio_browser.py with Playwright and local Chromium, or
pass --channel chrome to use Chrome. The browser has no network access.
"""

import argparse
import tempfile
import wave
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from studio import SKILL, bundle, example_font


def layouts(page):
    for w in (320, 375, 630, 801, 912, 1280):
        page.set_viewport_size({"width": w, "height": 804})
        overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        assert overflow == 0, (page.title(), w, overflow)


def studies(page, assets):
    page.goto((assets / "studies.html").as_uri() + "#stagger")
    read = page.evaluate
    assert read("[study.slug,current,running]") == ["stagger", 350, False]
    layouts(page)
    page.locator("#prev").click()
    assert read("current") == 349
    page.locator("#next").click()
    assert read("current") == 350
    seen = []
    for steps in (0, 2, 3, 5, 0):
        page.locator("#delay").select_option(str(steps))
        assert read("current") == 350
        seen.append(read("screenCanvas.toDataURL('image/jpeg',.9)"))
    assert len(set(seen)) == 4 and seen[0] == seen[-1]
    page.evaluate("document.activeElement.blur()")
    for i, slug in enumerate(("palette", "time", "undo", "stagger"), 1):
        page.keyboard.press(str(i))
        assert read("study.slug") == slug
        page.keyboard.press("End")
        assert read("current === study.length-1 && !running")
        page.keyboard.press("Shift+ArrowLeft")
        assert read("current === study.length-7")
        for layer in ("type", "art", "all"):
            page.locator("#layer").select_option(layer)
            # Going backwards should return the same pixels. Use the same
            # browser and font instance, without a platform-specific snapshot.
            delta = read("""()=>{
              const sample=f=>{
                frameProof(f)
                return ctx.getImageData(0,0,ctx.canvas.width,ctx.canvas.height).data
              }
              const mid=sample(study.still)
              sample(study.length-1)
              const back=sample(study.still)
              let drift=0
              for(let i=0;i<mid.length;i+=13)drift+=Math.abs(mid[i]-back[i])
              return 13*drift/mid.length
            }""")
            assert delta < 0.1, (slug, layer, delta)
        page.evaluate("document.activeElement.blur()")
    print("Four studies, all layers, frame stepping and four timings passed.")


def phrasing(page, assets, font):
    page.goto((assets / "phrasing.html").as_uri())
    find = page.locator
    read = page.evaluate
    assert not read("playing")
    find("#file").set_input_files(font)
    page.get_by_role("button", name=font.name, exact=True).wait_for()
    line = find("#copyline")
    line.fill("Keep | the | beat.")
    find("#start1").press("ArrowRight")
    assert read("starts") == [4, 24, 41]
    line.fill("Keep |  | beat.")
    assert find("#copy").is_disabled() and find("#html").is_disabled()
    line.fill("Keep | the | beat.")
    assert read("starts") == [4, 24, 41]
    assert read("valid && parts.length === 3")
    assert abs(read("(parts[0].start+parts.at(-1).end)/2-W/2")) < 4
    # Cover the end of the timeline, including independent centering.
    find("#move").press("End")
    find("#start2").press("End")
    assert find("#save").is_disabled()
    find("#start2").press("Home")
    assert read("starts[2]===24 && valid")
    assert "069" in find("#finish").inner_text()
    find("#save").click()
    find("#style").select_option("mask")
    read("jump(31)")
    for mode in ("mask", "soft", "mask"):
        assert read("[current,settings().soft]") == [31, mode == "soft"]
        sample = find("#code").text_content()
        assert "move=50" in sample and ("phrase.read" in sample) == (mode == "soft")
        compile(sample, "words.py", "exec")
        find("#switch").click()
    find("#switch").click()
    assert not find("#balance").is_visible()
    find("#restart").click()

    # Two and a half seconds of silence. Exercise the local audio clock,
    # including a late inset which requires padding at the end of the file.
    clip = assets.parent.parent / "silence.wav"
    with wave.open(str(clip), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", ""))
        w.writeframes(bytes(240000))
    find("#waveFile").set_input_files(clip)
    find("#soundRow").wait_for()
    find("#voiceFrame").press("ArrowRight")
    assert read("onset===1 && slice.length===120000")
    layouts(page)
    find("#loop").click()
    read("jump(138)")
    find("#play").click()
    page.get_by_role("button", name="Play", exact=True).wait_for()
    assert read("!playing && !voice && current===149")
    # Only the rendered ink should travel. Keep code-like text literal,
    # including a closing tag. A local recording stays in the editor.
    line.fill("</script> | Hot | & cold.")
    target = clip.parent / "words.html"
    with page.expect_download() as job:
        find("#html").click()
    job.value.save_as(target)
    raw = target.read_text("utf-8")
    assert raw.count("</script>") == 1 and "data:image/png;base64" in raw
    assert "data:audio" not in raw and clip.name not in raw and font.name not in raw
    take = page.context.new_page()
    try:
        take.goto(target.as_uri())
        take.evaluate("cinetic.ready")
        assert (
            take.locator("canvas").get_attribute("aria-label")
            == "</script> Hot & cold."
        )
        assert take.evaluate("take.starts") == read("starts")
        # Character shapes need to remain fixed on a hold even after a jump.
        assert take.evaluate("""()=>{
            const shot=f=>{cinetic.draw(f);return cinetic.canvas.toDataURL()}
            const end=shot(149)
            return shot(14)!==end && shot(148)===end
        }""")
    finally:
        take.close()
    find("#remove").click()
    assert read("!recording && !slice && !onset")
    print("Edited groups, A/B timing, Python and HTML export, audio playback passed.")


def rehearsal(page, assets, *, movie):
    """Keep overlapping captions inside both the plan and the movie preview."""
    import json
    import subprocess
    import sys

    work = assets.parent.parent / ("movie review" if movie else "plan")
    work.mkdir()
    beats = [
        dict(frame=i * 10, readable=i * 10, read_until=180, kind="product",
             label="Feature", line=f"功能 {i + 1}")
        for i in range(12)
    ]
    beats[1]["line"] = "عرض AI!"
    (work / "edit.json").write_text(json.dumps(beats), encoding="utf-8")
    args = ["--plan", "edit.json", "--fps", "60", "--seconds", "4"]
    if movie:
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=60:d=4",
            "-c:v", "libx264", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "film.mp4",
        ], cwd=work, check=True)
        args = ["film.mp4", "--silent", "--edit", "edit.json", "--launch", "--width", "64"]
    review = assets.parent / "scripts" / "review.py"
    subprocess.run(
        [sys.executable, "-B", review, *args, "--html", "--out", "proof"],
        cwd=work, check=True, stdout=subprocess.DEVNULL,
    )
    page.goto((work / "proof" / "index.html").as_uri())
    if movie:
        page.locator("#script").click()
        page.locator("#solo").click()
    stage = page.locator("#rehearsal" if movie else "#face")
    rows = page.locator("#list button" if movie else "#lines button")

    def check(count):
        text, margin, size = stage.evaluate("""async el => {
            await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
            const range = document.createRange()
            range.selectNodeContents(el)
            const box = el.getBoundingClientRect(), ink = range.getBoundingClientRect()
            const margin = Math.min(ink.top-box.top, box.bottom-ink.bottom,
                                    ink.left-box.left, box.right-ink.right)
            return [el.textContent, margin, getComputedStyle(el.firstElementChild || el).fontSize]
        }""")
        assert text == ("\n" if movie else "").join(b["line"] for b in beats[:count])
        assert margin >= -1, (page.title(), page.viewport_size, count, margin)
        return size

    page.set_viewport_size({"width": 390, "height": 844})
    rows.first.click()
    original = check(1)
    rows.nth(1).click()
    check(2)
    # The Arabic line below the Chinese one ends on the left, even after Latin text.
    assert stage.evaluate("""el => {
        const node = (el.lastElementChild || el).lastChild
        const range = document.createRange()
        function x(i) {
            range.setStart(node, i)
            range.setEnd(node, i + 1)
            return range.getBoundingClientRect().left
        }
        return x(node.length - 1) < x(node.data.lastIndexOf("A"))
    }""")
    rows.last.click()
    for w, h in ((390, 844), (1440, 844), (2880, 500), (390, 844)):
        page.set_viewport_size({"width": w, "height": h})
        check(12)
    rows.first.click()
    assert check(1) == original


def effects(page, assets):
    """Check all nine original, embedded effects in the local frame player."""
    import subprocess
    import sys

    outfile = assets.parent.parent / "all moves.html"
    subprocess.run(
        [
            sys.executable,
            "-B",
            assets.parent / "scripts" / "fx_preview.py",
            "--html",
            outfile,
            "--width",
            "160",
        ],
        check=True,
    )
    page.goto(outfile.as_uri() + "#halftone/43")

    def ready():
        page.locator("#play:enabled").wait_for()

    ready()
    assert page.evaluate("[reel.length,current,frame,running]") == [9, 8, 43, False]
    layouts(page)
    for i in range(9):
        page.keyboard.press(str(i + 1))
        ready()
        assert page.evaluate("current") == i
        assert page.evaluate(
            """()=>{
                const sample=()=>{
                    const a=ctx.getImageData(0,0,160,90).data
                    let h=0
                    for(let i=0;i<a.length;i+=20)h=(31*h+a[i])|0
                    return h
                }
                const states=[]
                for(let n=0;n<96;n++){show(n);states.push(sample())}
                for(let n=95;n>=0;n-=9){show(n);if(states[n]!==sample())return false}
                return new Set(states).size>10
            }"""
        )
    page.locator("#steps button").nth(1).click()
    page.keyboard.press("Shift+ArrowLeft")
    assert page.evaluate("[frame,location.hash]") == [37, "#halftone/37"]
    page.reload()
    ready()
    assert page.evaluate("[frame,current,running]") == [37, 8, False]
    print("Nine motion tests, timeline, backwards seeks and frame links passed.")


def export_canvas(browser, assets):
    """Prove the offline route, sample clock and the encoded interval."""
    import sys

    import cv2

    sys.path.insert(0, str(assets.parent / "scripts"))
    try:
        import canvas_movie as cm
    finally:
        sys.path.pop(0)
    work = assets.parent.parent / "local film"
    work.mkdir()
    for study, frame in zip(cm.STUDIES, (60, 63, 104, 350), strict=True):
        dest = work / f"{study}.png"
        cm.export(
            browser, *cm.source(None, study), dest, frame=frame, width=320, samples=3
        )
        still = cv2.imread(str(dest))
        assert still.shape == (180, 320, 3) and still.std() > 16, study
    # Read a shot made by Phrasing in a second, offline browser context.
    title = work / "title.png"
    cm.export(
        browser,
        *cm.source(work.parent / "words.html", None),
        title,
        frame=78,
        width=640,
    )
    assert cv2.imread(str(title)).std() > 10
    html = work / "été #1.html"
    html.write_text(
        """<!DOCTYPE html><canvas width="96" height="64"></canvas>
        <script src="draw.js"></script>""",
        encoding="utf-8",
    )
    code = work / "draw.js"
    code.write_text(
        """const canvas=document.querySelector('canvas'),p=canvas.getContext('2d')
    window.cinetic={
        canvas, cuts:[3],fps:60,frames:18,
        ready:new Promise(done=>setTimeout(()=>{window.init=true;done()},12)),
        async draw(t,n){
            if(!window.init||Math.abs(n-t)>1||n<2)throw Error('wrong clock')
            if(n===3 && t<3)throw Error('cross-cut exposure')
            p.clearRect(0,0,96,64)
            p.fillStyle=n===2?'red':'blue'
            if(t>=3||t<2.1)p.fillRect(0,0,96,64)
        }
    }""",
        encoding="utf-8",
    )
    src = cm.source(html, None)
    still = work / "first.png"
    cm.export(browser, *src, still, frame=2, samples=3, shutter=0.75)
    # The last subframe is transparent. The two opaque red samples retain
    # their full weight, with a black matte under the third.
    b, g, r = map(int, cv2.imread(str(still))[8, 8])
    assert b == g == 0 and 168 <= r <= 172, (b, g, r)
    movie = work / "proof.mp4"
    cm.export(browser, *src, movie, span=(2, 6), samples=3, shutter=0.75)
    reader = cv2.VideoCapture(str(movie))
    try:
        assert reader.get(cv2.CAP_PROP_FPS) == 60
        colors = [reader.read()[1][32, 40].tolist() for _ in range(4)]
        assert not reader.read()[0]
        assert colors[0][2] > 135 and all(
            b > 200 and r < 20 for b, _, r in colors[1:]
        ), colors
    finally:
        reader.release()
    # Stateful animation should fail before even opening a file.
    code.write_text(
        """let n=0
        const canvas=document.querySelector('canvas'),p=canvas.getContext('2d')
        window.cinetic={canvas,fps:24,frames:5,draw(){
            p.fillStyle='rgb('+(++n*38)+',0,0)'
            p.fillRect(0,0,96,64)
        }}""",
        encoding="utf-8",
    )
    rejected = work / "bad.mp4"
    try:
        cm.export(browser, *src, rejected)
        raise AssertionError("Skipped seek check.")
    except ValueError as exc:
        assert "changes on replay" in str(exc)
    assert not rejected.exists()
    print(
        "Four stills, local scripts, cuts, matte, movie timing and seek checks passed."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Optional installed Chromium channel")
    parser.add_argument(
        "--font", type=Path, help="Local regular or medium sans TTF or OTF"
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Include the effects player and Canvas renderer (NumPy, OpenCV, FFmpeg).",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Tests require assertions. Remove -O or PYTHONOPTIMIZE.")
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        archive = Path(temp) / "candidate.zip"
        bundle(archive)
        with zipfile.ZipFile(archive) as source:
            source.extractall(temp)
        assets = Path(temp) / SKILL.name / "assets"
        browser = pw.chromium.launch(
            headless=True,
            channel=args.channel,
            args=["--mute-audio", "--disable-gpu", "--disable-background-networking"],
        )
        try:
            context = browser.new_context(offline=True, reduced_motion="reduce")
            failures = []
            context.on("weberror", lambda error: failures.append(str(error.error)))
            context.on(
                "console",
                lambda m: failures.append(m.text) if m.type == "error" else None,
            )
            page = context.new_page()
            studies(page, assets)
            assert not failures, failures
            phrasing(page, assets, example_font(args.font))
            assert not failures, failures
            rehearsal(context.new_page(), assets, movie=False)
            assert not failures, failures
            if args.export:
                rehearsal(context.new_page(), assets, movie=True)
                assert not failures, failures
                effects(context.new_page(), assets)
                assert not failures, failures
            context.close()
            if args.export:
                export_canvas(browser, assets)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
