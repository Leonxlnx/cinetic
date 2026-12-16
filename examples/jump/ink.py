"""Change the ink, then render the same five seconds or inspect one frame."""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import skia as sk

import spring


ink = "Cobalt"


def frame(at, palette):
    """The original shot at a time in frames. Fractional times give motion blur."""
    surface = sk.Surface(1920, 1080)
    spring.draw(surface.getCanvas(), at, palette)
    rgba = surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)
    return cv.cvtColor(rgba, cv.COLOR_RGBA2RGB)


def shutter(seconds):
    f = round(seconds * spring.FPS)
    if 223 <= f <= 231:
        return 10  # fastest part of the splash
    if 78 <= f <= 222 or 232 <= f <= 246:
        return 4
    return 1


def write(palette, still=None, output=None):
    if palette not in spring.INKS:
        raise ValueError(f"Unknown ink {palette!r}. Choose from {', '.join(spring.INKS)}.")
    target = Path(output) if output else Path(
        f"{palette}.mp4" if still is None else f"{palette}-{still:03d}.png"
    )
    ext = ".mp4" if still is None else ".png"
    if target.suffix.lower() != ext:
        raise ValueError(f"Choose a {ext} destination.")
    if target.exists():
        raise FileExistsError(f"{target} already exists. Choose a new path with --output.")
    if still is not None:
        if not 0 <= still < spring.FRAMES:
            raise ValueError("Choose a frame from 0 through 299.")
        image = frame(still, palette)
        ok, data = cv.imencode(".png", cv.cvtColor(image, cv.COLOR_RGB2BGR))
        if not ok:
            raise RuntimeError("Could not encode the frame.")
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("xb") as file:
            file.write(data)
    else:
        scripts = Path(__file__).resolve().parents[2] / "skills" / "cinetic-studio" / "scripts"
        sys.path.insert(0, str(scripts))
        try:
            from stage import render
        finally:
            sys.path.pop(0)
        render(
            lambda t, i: frame(t * spring.FPS, palette),
            target,
            spring.FRAMES / spring.FPS,
            fps=spring.FPS,
            samples=shutter,
            shutter=0.36,
            threads=2,
            check=lambda i: print(f"{palette}  {i}/{spring.FRAMES}", flush=True),
        )
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ink", choices=list(spring.INKS), default=ink)
    parser.add_argument("--frame", type=int, help="Draw one PNG, numbered from 0 to 299.")
    parser.add_argument("--output", type=Path, help="A new MP4 or PNG path.")
    args = parser.parse_args()
    cv.setNumThreads(1)
    try:
        path = write(args.ink, args.frame, args.output)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    print(path.resolve())


if __name__ == "__main__":
    main()
