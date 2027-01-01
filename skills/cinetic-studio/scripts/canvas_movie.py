"""Render a trusted local canvas film by frame index. See references/tools.md.

The author supplies window.cinetic = { canvas, fps, frames, draw(frame, index),
ready?, cuts? }. Render mode sets ?cinetic=render. No screen or sound recording.
"""

import argparse
import base64
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import numpy as np
import stage

SITE = "https://cinetic.invalid"
STUDIES = ("palette", "time", "undo", "stagger")


def asset(root, url):
    """Serve only real files below the document directory, including linked fonts."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != "cinetic.invalid":
        raise ValueError("Keep the movie and its assets local.")
    path = unquote(parts.path[1:], errors="strict")
    if any(ch in path for ch in ("\\", ":", "\0")) or any(
        name in ("", ".", "..") for name in path.split("/")
    ):
        raise ValueError("Invalid asset path.")
    target = (root / path).resolve(strict=True)
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("Asset outside the movie directory.")
    return target


def source(page, study):
    if (page is None) == (study is None):
        raise ValueError("Supply one local HTML file or --study.")
    if study is not None:
        if study not in STUDIES:
            raise ValueError("Unknown study.")
        page = Path(__file__).resolve().parents[1] / "assets" / "studies.html"
    entry = page.resolve(strict=True)
    if not entry.is_file() or entry.suffix.lower() not in (".html", ".htm"):
        raise ValueError("Use a local HTML file.")
    url = f"{SITE}/{quote(entry.name)}?cinetic=render"
    if study:
        url += "#" + study
    return entry.parent, url


def spec(data, width=None):
    """Check the export contract before opening the encoder."""
    w, h, fps, frames, cuts = data
    if not all(type(v) is int and v > 0 for v in (w, h, fps, frames)):
        raise ValueError(
            "Canvas dimensions, frame count and fps must be positive integers."
        )
    if not isinstance(cuts, list) or not all(
        type(n) is int and 0 <= n < frames for n in cuts
    ):
        raise ValueError("cuts should list the first frames of shots.")
    if width is None:
        width = w
    if type(width) is not int or not 0 < width <= w or width % 2 or h * width % (2 * w):
        raise ValueError(
            f"Choose an even width up to {w} that gives an even height at {w}:{h}."
        )
    return width, h * width // w, fps, frames, frozenset(cuts)


# Wait for the page's actual dependencies. Read the canvas, without the DOM,
# transport, CSS scale, cursor or device pixel ratio.
START = """async () => {
    const film = window.cinetic
    if (!film || typeof film.draw !== 'function')
        throw Error('Expose window.cinetic and its draw function in ?cinetic=render mode.')
    let timer
    try {
        await Promise.race([
            (async () => {await film.ready; await document.fonts.ready})(),
            new Promise((_,no) => {timer = setTimeout(()=>no(Error('Film not ready.')),60000)})
        ])
    } finally { clearTimeout(timer) }
    const {canvas,fps,frames,cuts = []} = film
    if (!(canvas instanceof HTMLCanvasElement)) throw Error('Missing film canvas.')
    return [canvas.width,canvas.height,fps,frames,cuts]
}"""

# Average shutter samples in the page to transfer one lossless frame per tick.
# Matte each exposure before compositing. A transparent layer over black must
# never reveal a previous exposure or the previous frame.
BUILD = """([width,height]) => {
    const film = window.cinetic, source = film.canvas
    const w=source.width, h=source.height
    const surface=()=>{
        const c = document.createElement('canvas')
        c.width=width; c.height=height
        const g=c.getContext('2d',{alpha:false})
        g.imageSmoothingQuality='high'
        return g
    }
    const matte=surface(), output=surface()
    return async ([times,index]) => {
        for (const [j,time] of times.entries()) {
            const drawing=film.draw(time,index)
            if (drawing && typeof drawing.then==='function') {
                let timer
                try {
                    const timeout = new Promise((_,no) => {
                        timer=setTimeout(()=>no(Error('Frame '+index+' did not resolve.')),60000)
                    })
                    await Promise.race([drawing,timeout])
                } finally { clearTimeout(timer) }
            }
            if (source!==film.canvas || source.width!==w || source.height!==h)
                throw Error('Canvas changed during export at frame '+index)
            matte.fillStyle='#000'
            matte.fillRect(0,0,width,height)
            matte.drawImage(source,0,0,width,height)
            output.globalAlpha=1/(j+1)
            output.drawImage(matte.canvas,0,0)
        }
        return output.canvas.toDataURL('image/png').split(',')[1]
    }
}"""

# Start a frame and return at once. The timer lets this call finish before the
# page gets busy. The page hands the frame over when it is done, while the other
# pages draw and the encoder works.
AHEAD = """(capture, args) => {
    capture.next = new Promise((done,no) => setTimeout(() =>
        capture(args).then(data => window.cineticFrame(args[1], data)).then(done,no)))
    capture.next.catch(() => {})
}"""


def export(
    browser,
    root,
    url,
    dest,
    *,
    frame=None,
    span=None,
    width=None,
    samples=1,
    shutter=0.42,
    threads=2,
    workers=1,
):
    """Use fresh offline browser contexts. Supply only your own trusted page.
    Movies can draw on several pages at once. The frames and their order stay the same.
    """
    if dest.exists():
        raise FileExistsError(dest)
    if dest.suffix.lower() != (".png" if frame is not None else ".mp4"):
        raise ValueError("Use .png with --still or .mp4 with --movie.")
    if frame is not None and span is not None:
        raise ValueError("Use --range with a movie.")
    if not 1 <= samples <= 16 or not 0 <= shutter <= 1 or min(threads, workers) < 1:
        raise ValueError(
            "Use 1..16 samples, shutter 0..1 and positive threads and workers."
        )
    contexts = []
    errors = []
    arrived = {}

    def serve(route):
        try:
            path = asset(root, route.request.url)
        except (ValueError, OSError, RuntimeError):
            errors.append(
                "Missing or nonlocal asset: " + route.request.url.split("?")[0]
            )
            return route.abort()
        route.fulfill(path=path)

    def verify():
        if errors:
            raise RuntimeError(errors[0])

    def load():
        ctx = browser.new_context(
            offline=True,
            reduced_motion="reduce",
            service_workers="block",
            accept_downloads=False,
            viewport={"width": 1920, "height": 1080},
        )
        contexts.append(ctx)
        ctx.expose_binding(
            "cineticFrame", lambda _, n, data: arrived.update({n: data})
        )
        ctx.route("**/*", serve)
        page = ctx.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url, wait_until="load", timeout=60000)
        verify()
        return page, page.evaluate(START)

    try:
        page, facts = load()
        w, h, fps, count, cuts = spec(facts, width)
        start, stop = (frame, frame + 1) if frame is not None else span or (0, count)
        if not 0 <= start < stop <= count:
            raise ValueError(f"Frame interval outside 0..{count - 1}.")
        grab = page.evaluate_handle(BUILD, [w, h])

        def shot(n):
            return [stage.shutter_times(n, 1, samples, shutter, n in cuts), n]

        def ask(n):
            return grab.evaluate("(capture, args) => capture(args)", shot(n))

        def png(n, data):
            verify()
            if not data:
                raise RuntimeError(f"No pixels returned at frame {n}.")
            return base64.b64decode(data, validate=True)

        print(
            f"{w} x {h}, {fps} fps, [{start}, {stop}), {samples} sample(s)", flush=True
        )
        if frame is not None:
            data = png(frame, ask(frame))
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as file:
                file.write(data)
            return
        import cv2

        def rgb(n, data):
            encoded = np.frombuffer(png(n, data), np.uint8)
            image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
            if image is None:
                raise RuntimeError(f"Failed to decode frame {n}.")
            return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        mid = (start + stop) // 2
        a = rgb(mid, ask(mid))
        ask(start)
        if cv2.absdiff(a, rgb(mid, ask(mid))).mean() > 0.05:
            raise ValueError(
                f"Frame {mid} changes on replay. Derive every pose from its frame index."
            )
        del a
        # Deal the frames to the pages in turn. Each page has one frame on the way.
        grabs = [grab]
        for _ in range(1, min(workers, stop - start)):
            grabs.append(load()[0].evaluate_handle(BUILD, [w, h]))

        def begin(n):
            if n < stop:
                grabs[(n - start) % len(grabs)].evaluate(AHEAD, shot(n))

        def scene(_, n):
            # Fill up to one round of frames, then replace each one the encoder takes.
            for m in islice(frames, len(grabs) - len(images)):
                grabs[(m - start) % len(grabs)].evaluate("capture => capture.next")
                begin(m + len(grabs))
                images.append(pool.submit(rgb, m, arrived.pop(m)))
            return images.popleft().result()

        frames, images = iter(range(start, stop)), deque()
        for n in range(start, start + len(grabs)):
            begin(n)
        with ThreadPoolExecutor(len(grabs)) as pool:
            stage.render(
                scene,
                dest,
                count / fps,
                width=w,
                height=h,
                fps=fps,
                start=start,
                stop=stop,
                threads=threads,
                check=lambda n: print(f"Frame {n} of {stop - 1}", flush=True),
            )
    finally:
        for ctx in contexts:
            ctx.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "html", type=Path, nargs="?", help="Your trusted local HTML file"
    )
    parser.add_argument("--study", choices=STUDIES, help="Use a bundled study instead")
    out = parser.add_mutually_exclusive_group(required=True)
    out.add_argument("--movie", type=Path, help="Silent Rec.709 MP4")
    out.add_argument("--still", type=Path, help="PNG of one frame")
    parser.add_argument("--frame", type=int, help="Absolute still index, default 0")
    parser.add_argument(
        "--range",
        type=int,
        nargs=2,
        metavar=("FIRST", "STOP"),
        help="Stop exclusive, absolute frame numbers",
    )
    parser.add_argument(
        "--width", type=int, help="Downsize, preserving the canvas aspect ratio"
    )
    parser.add_argument(
        "--samples", type=int, default=1, help="Shutter samples per frame, 1..16"
    )
    parser.add_argument(
        "--shutter", type=float, default=0.42, help="Fraction of a frame, 0..1"
    )
    parser.add_argument("--threads", type=int, default=2, help="Encoder threads")
    parser.add_argument(
        "--workers", type=int, default=1, help="Pages drawing a movie at the same time"
    )
    parser.add_argument("--channel", help="Use installed Chrome with --channel chrome")
    args = parser.parse_args()
    if args.frame is not None and not args.still:
        parser.error("--frame requires --still")
    try:
        root, url = source(args.html, args.study)
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        parser.error(
            "Use a project environment with Python Playwright and local Chromium."
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    try:
        if args.movie:
            import cv2

            cv2.setNumThreads(1)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                channel=args.channel,
                headless=True,
                args=[
                    "--mute-audio",
                    "--disable-gpu",
                    "--disable-background-networking",
                ],
            )
            try:
                export(
                    browser,
                    root,
                    url,
                    args.movie or args.still,
                    frame=(args.frame or 0) if args.still else None,
                    span=args.range,
                    width=args.width,
                    samples=args.samples,
                    shutter=args.shutter,
                    threads=args.threads,
                    workers=args.workers,
                )
            finally:
                browser.close()
    except (Error, ImportError, RuntimeError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
