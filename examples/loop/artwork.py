"""One side of a four-second record loop. All motion is a function of time.

The line to change is in cover.py. This example uses Cinetic Studio's local
stage and does not require fonts, an account or external assets.
"""

from functools import lru_cache
from math import cos, sin, tau
from pathlib import Path
import sys

import cv2
import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
FPS, DURATION = 60, 4
# The frame is in 1920 × 1080 units even in a small preview.
PAPER = {"Bloom": 0xFFFFF3EB, "Orbit": 0xFFEBEDFF, "Ripple": 0xFFE5F8F3}
LINEAR = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNearest)


def ease(t, a, b):
    x = max(0.0, min((t - a) / (b - a), 1.0))
    return x**3 * (10.0 + x * (-15.0 + 6.0 * x))


def image(pixels):
    return sk.Image.fromarray(
        np.ascontiguousarray(pixels),
        colorType=sk.kRGBA_8888_ColorType,
        alphaType=sk.kPremul_AlphaType,
        copy=True,
    ).withDefaultMipmaps()


def grid(n):
    x = np.arange(n, dtype="f") / (n / 2) - 1 + 1 / n
    return x[None, :], x[:, None]


@lru_cache(maxsize=2)
def contact(round_shape):
    """Two penumbras in one texture. The closer one gives the edge its thickness."""
    x, y = grid(512)
    # A rectangular softbox has separable edges. A max-distance field would
    # produce a hard diagonal crease at every corner of the sleeve.
    def falloff(width):
        if round_shape:
            return (1 - np.tanh((np.hypot(x, y) - 0.8) * width)) / 2
        sx = (1 - np.tanh((abs(x) - 0.8) * width)) / 2
        return sx * sx.T

    rgba = np.zeros((512, 512, 4), dtype=np.uint8)
    rgba[:, :, 3] = 68 * falloff(14) + 77 * falloff(73)
    return image(rgba)


@lru_cache(maxsize=1)
def grooves():
    """Nonuniform grooves and a moving highlight, separate from the printed label."""
    n = 1152
    x, y = grid(n)
    r = np.hypot(x, y)
    angle = np.arctan2(y, x)
    reflection = abs(np.cos(angle - 1.1))
    value = 13 + 52 * reflection**16 + 33 * reflection**80 + 24 * abs(np.cos(angle + 0.64))**12
    value += (np.cos(r * 930) + 0.57 * np.cos(r * 608)) * (3 + reflection**7 * 4)
    for radius in (0.413, 0.59, 0.722, 0.861, 0.958, 0.973):
        value += np.where(abs(r - radius) < 0.005, 13, 0)
    value *= np.where(r > 0.984, 0.46, 1)
    value += 31 * np.exp(-((r - 0.981) * 372) ** 2) * reflection**4
    alpha = np.clip((1 - r) * (n / 2), 0, 1)
    return image(np.stack((value * alpha, (value + 1) * alpha, (value + 6) * alpha,
                           255 * alpha), axis=-1).astype("uint8"))


@lru_cache(maxsize=3)
def sleeve(cover):
    file = HERE / (cover.lower() + ".svg")
    dom = sk.SVGDOM.MakeFromStream(sk.FILEStream(str(file)))
    plate = sk.Surface(1280, 1280)
    c = plate.getCanvas()
    c.clear(0)
    c.scale(1.28, 1.28)
    dom.render(c)
    # A paper fold and a slight variation in ink density stay fixed to the
    # print. A time-dependent texture here would shimmer as the jacket turns.
    pixels = plate.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)
    x = np.arange(1280, dtype="f") / 1280
    fold = 1 - 0.074 * np.exp(-((x - 0.014) / 0.003) ** 2)
    fold += 0.06 * np.exp(-((x - 0.018) / 0.003) ** 2)
    grain = np.random.default_rng(42).standard_normal((1280, 1280), dtype="f")
    tint = pixels[:, :, :3] * fold[None, :, None] + 3.2 * grain[:, :, None]
    pixels[:, :, :3] = np.clip(tint + 0.5, 0, 255)
    return image(pixels)


def square(c, im, x, y, angle, width):
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    c.drawImageRect(im, sk.Rect.MakeXYWH(-width / 2, -width / 2, width, width), LINEAR)
    c.restore()


@lru_cache(maxsize=3)
def label(cover):
    """Print the center detail of the same sleeve onto the small paper label."""
    face = sk.Surface(480, 480)
    c = face.getCanvas()
    c.clear(0)
    radius = 240
    c.translate(radius, radius)
    c.clipPath(sk.Path().addCircle(0, 0, 238), doAntiAlias=True)
    left, top, size = {
        "Bloom": (-10.45, -74.1, 950),
        "Ripple": (-0.7, 0, 712),
        "Orbit": (5.4, -31.50, 900),
    }[cover]
    square(c, sleeve(cover), left, top, 0, size)
    c.drawCircle(0, 0, 237, sk.Paint(Color=0xFF111119, Style=sk.Paint.kStroke_Style,
                                    StrokeWidth=7, AntiAlias=True))
    for r, color in [(20, 0xFFFFF9ED), (13, 0xFF13121B), (6.3, PAPER[cover])]:
        c.drawCircle(0, 0, r, sk.Paint(Color=color, AntiAlias=True))
    return face.makeImageSnapshot().withDefaultMipmaps()


@lru_cache(maxsize=12)
def native_pixels(im, level):
    data = im.toarray(colorType=sk.kN32_ColorType, alphaType=sk.kPremul_AlphaType)
    if level:
        size = im.width() // 2**level
        return cv2.resize(data, (size, size), interpolation=cv2.INTER_AREA)
    return data


def stamp(c, im, x, y, angle, width):
    """Project a premultiplied print at the final size to avoid resampling the type."""
    level = 0
    while im.width() / 2**level > 1.77 * width:
        level += 1
    data = native_pixels(im, level)
    n = data.shape[0]
    transform = cv2.getRotationMatrix2D(((n - 1) / 2, (n - 1) / 2), -angle, width / n)
    edge = (abs(transform[0, 0]) + abs(transform[0, 1])) * n
    extent = int(edge) + 6
    left, top = int(x - extent / 2), int(y - extent / 2)
    transform[0, 2] += x - left - n / 2
    transform[1, 2] += y - top - n / 2
    tile = cv2.warpAffine(data, transform, (extent, extent))
    plate = sk.Image.fromarray(tile, colorType=sk.kN32_ColorType,
                               alphaType=sk.kPremul_AlphaType, copy=False)
    c.drawImage(plate, left, top)


def draw(c, cover, seconds):
    """Draw into a Skia canvas. 0 and 4 seconds are the same pose."""
    if cover not in PAPER:
        raise ValueError(f"Choose one of {', '.join(PAPER)}.")
    t = seconds % DURATION
    phase = tau * t / DURATION
    c.clear(PAPER[cover])
    open_ = ease(t, 0.01, 0.78) - ease(t, 3.11, 3.99)
    exchange = ease(t, 1.14, 2.03) - ease(t, 2.49, 3.21)
    # The disc and the jacket exchange sides in depth. Change draw order
    # only when separated, so a hidden surface never pops through the print.
    across = 1 - 2 * exchange
    lift = sin(exchange * tau / 2)
    distance = open_ * (399 - 14 * cos(phase * 2))
    pivot = distance * across
    shift = 15 * sin(phase * 2)
    center = 960 + shift
    height = 875 - 166 * open_ + 26 * sin(phase) - 49 * lift
    size = 0.983 * height + 66 * lift
    angle = -5.3 * across + 2.4 * sin(phase)
    tilt = 20 * lift

    def jacket():
        x, y = center - pivot, 540 - 79 * lift + 6 * sin(phase)
        stamp(c, contact(False), x - 4, y + 10, angle + tilt, 1.25 * height)
        stamp(c, sleeve(cover), x, y, angle + tilt, height)

    def disc():
        x, y = center + pivot, 540 + 121 * lift - 6 * sin(phase)
        stamp(c, contact(True), x - 4, y + 14 + 23 * lift, 0, 1.25 * size)
        stamp(c, grooves(), x, y, 13 * sin(phase) + 32 * lift, size)
        stamp(c, label(cover), x, y, 180 * t + 76 * sin(phase), size * 0.398)

    if 1.045 < t < 2.372:
        jacket()
        disc()
    else:
        disc()
        jacket()


def frame(cover, seconds, width=1920):
    surface = sk.Surface(width, width * 9 // 16)
    canvas = surface.getCanvas()
    canvas.scale(width / 1920, width / 1920)
    draw(canvas, cover, seconds)
    data = surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType, alphaType=sk.kPremul_AlphaType)
    return cv2.cvtColor(data, cv2.COLOR_RGBA2RGB)


def press(cover):
    """Export a new file to the caller's directory. Keep previous takes intact."""
    sys.path.insert(0, str(HERE.parents[1] / "skills" / "cinetic-studio" / "scripts"))
    import stage

    if cover not in PAPER:
        raise ValueError(f"Choose one of {', '.join(PAPER)}.")
    cv2.setNumThreads(1)
    target = Path(f"{cover}.mp4")
    take = 1
    while target.exists():
        take += 1
        target = Path(f"{cover}-{take}.mp4")
    print(f"Rendering {target} at {FPS} fps")
    stage.render(lambda t, i: frame(cover, t), target, DURATION, fps=FPS, samples=2, threads=2)
    print(target.resolve())
