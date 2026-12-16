"""Cinetic | Jump. A prompt, a takeoff and an ink print.

Time in the drawing routines is in 60 Hz frames, positions are in a
1920 by 1080 gate. No sequential simulation or installed fonts needed.
"""
import json
from functools import lru_cache
from math import cos, exp, pi, radians, sin
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk

PAPER = "FAF9F6"
TYPE = "0D1012"
# Each set contains four printing inks ordered from shadow to light,
# followed by the two colors that break loose at the rim.
INKS = {
    "Cobalt": ("071047", "1231B4", "154CF7", "76CFF6", "FF5F19", "FFBB4D"),
    "Coral": ("4C0721", "C31849", "FF4928", "FFD18C", "5038D6", "AE85FF"),
    "Lagoon": ("002529", "056767", "08AE97", "B5F8BD", "E81765", "FFB5D9"),
}
FPS = 60
FRAMES = 300
IMPACT = 225
CENTER = 386.136


def part(f, a, b):
    return min(1., max(0., (f - a) / (b - a)))


def smooth(f, a, b):
    t = part(f, a, b)
    return t * t * (3 - 2 * t)


def fast(f, a, b, power=4.):
    return 1. - (1. - part(f, a, b)) ** power


def arc(f, *keys):
    """Cubic animation with key velocities in pixels per frame."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, v, *i), (b, w, *j) in zip(keys, keys[1:]):
        if f <= b:
            begin = (b - a) * (i[0] if i else 0.)
            end = (b - a) * (j[0] if j else 0.)
            t = (f - a) / (b - a)
            return v + t * (begin + t * (3 * (w - v) - end - 2 * begin +
                                         t * (2 * (v - w) + end + begin)))
    return keys[-1][1]


def color(h, alpha=1.):
    return sk.ColorSetARGB(round(max(0., min(1., alpha)) * 255), *bytes.fromhex(h))


def paint(h, alpha=1., width=0, blur=0):
    p = sk.Paint(AntiAlias=True)
    if isinstance(h, str):
        p.setColor(color(h, alpha))
    else:
        p.setShader(h)
        p.setAlphaf(max(0., min(1., alpha)))
    if width:
        p.setStrokeWidth(width)
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    if blur > .2:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle, blur))
    return p


def grad(a, b, *cols):
    return sk.GradientShader.MakeLinear((a, b), [color(h) for h in cols])


def shape(contours):
    path = sk.Path()
    for points in contours:
        for verb, *params in points:
            {"M": path.moveTo, "L": path.lineTo, "Q": path.quadTo,
             "C": path.cubicTo, "Z": path.close}[verb](*params)
    return path


@lru_cache(maxsize=1)
def letters():
    data = json.loads(Path(__file__).with_name("print.json").read_text("utf-8"))
    drawings = []
    for g in data:
        outlines = g["contours"]
        dot = g["letter"] == "j"
        drawings.append((shape(outlines[:1] if dot else outlines),
                         (g["x"] + g["right"]) * .5, g["right"],
                         shape(outlines[1:]) if dot else None))
    return drawings


def text(c, f, inks):
    # The insertion point tracks the ink edge, including the spaces.
    times = (10, 13, 16, 18, 24, 27, 30, 35, 38, 40, 43, 52, 55, 58, 60)
    x = -526.
    for n, (glyph, _, right, dot) in enumerate(letters()):
        if f < times[n]:
            break
        q = fast(f, times[n], times[n] + 4)
        x = x + (right + 12. - x) * fast(f, times[n] - .68, times[n] + 1.65)
        if n >= 11:
            continue
        a = smooth(f, 80 - n * .66, 104 - n * .66)
        if a >= 1.:
            continue
        c.save()
        c.translate(960. - 86 * a * a, 540. + (1 - q) * 9 + a * 108.)
        c.drawPath(glyph, paint(TYPE, q * (1. - a), blur=4.5 * (1. - q) + a * 8))
        c.restore()
    # Blue caret tips over to make a springboard beneath the last word.
    if f < 106:
        w = arc(f, (0, 0), (6, 8), (65, 8), (71, 13), (78, 9), (92, 3), (102, 0))
        length = arc(f, (0, 4), (7, 126), (62, 126), (69, 29), (78, 290), (86, 323), (104, 0))
        dx = x if f < 62 else arc(f, (62, 525.), (68, 531), (78, CENTER), (99, CENTER - 92))
        dy = arc(f, (0, 0), (62, 0), (71, 82), (80, 77), (88, 59), (103, 55))
        c.save()
        c.translate(960 + dx, 540 + dy)
        c.rotate(90. * smooth(f, 67, 76))
        p = sk.Path().moveTo(0, -length * .5)
        p.quadTo(arc(f, (62, 0), (77, 0), (82, 42), (89, -29), (97, 3), (101, 0)),
                 0, 0, length * .5)
        if w > .01:
            c.drawPath(p, paint(inks[2], width=w))
        c.restore()


def pose(f):
    """Follow a single piece of type. Compressions pivot near its feet."""
    x = arc(f, (0, 1346.136), (81, 1346.136), (93, 1128, -34),
            (122, 508, -1.65), (130, 506), (158, 770, 14), (188, 1126, 5),
            (195, 1150), (225, 960), (234, 938), (269, 960))
    y = arc(f, (0, 540), (72, 540), (82, 573), (88, 437, -22),
            (101, 312), (122, 687, 42), (126, 744), (134, 553, -31),
            (153, 382, -4.4), (175, 356), (192, 415, 5), (210, 501, 6),
            (224.9, 653, 24), (228, 675), (244, 514), (264, 540), (289, 535))
    z = arc(f, (0, 1.), (82, 1.), (103, 1.33, .021), (120, 1.58),
            (131, 1.57), (173, 2.77, .027), (192, 3.19), (204, 2.94, -.05), (222, 2.04),
            (226, 2.04), (243, 2.145), (270, 2.05), (300, 2.01))
    rotation = arc(f, (0, 0), (83, 0), (96, -9), (115, 7), (123, 0),
                   (130, -8), (144, -22), (172, -9, .8), (197, 8),
                   (224, 0), (238, -3.2), (266, 0))
    stretch = arc(f, (0, 1), (73, 1), (82, .66), (87, 1.13), (100, 1),
                  (119, 1.09), (125, .55), (133, 1.24), (160, 1), (207, 1),
                  (222, 1.19), (227, .64), (239, 1.075), (260, 1))
    return x, y, z, rotation, stretch


def fly(c, f, inks):
    for n, (glyph, center, right, dot) in enumerate(letters()[-4:]):
        p = fast(f, (52, 55, 58, 60)[n], (56, 59, 62, 64)[n])
        if not p:
            continue
        # The leading letter leaves first in each direction. All meet the
        # same baseline on contact, keeping the impression crisp.
        delay = smooth(f, 81, 97) * (1. - smooth(f, 102, 122)) * (n - 1.5)
        delay += smooth(f, 128, 150) * (1. - smooth(f, 202, 221)) * (1.5 - n) * 1.67
        delay += smooth(f, 228, 238) * (1. - smooth(f, 239, 263)) * (n - 1.5) * 1.55
        t = f - delay
        x, y, z, angle, scale = pose(t)
        lift = smooth(t, 125, 165) * (1 - smooth(t, 194, 221))
        space = (center - CENTER) * (1. + .21 * lift)
        c.save()
        c.translate(x, y + 9 * (1 - p))
        c.rotate(angle)
        c.scale(z / scale ** .35, z * scale)
        c.translate(space, 0.)
        c.rotate((n - 1.5) * 7 * lift)
        c.translate(-center, 0)
        col = TYPE if f < IMPACT else "FFFEF8"

        def letter_paint():
            # Invert the substrate as the ink passes under the first and
            # last letters. They stay legible on both sides of the wave.
            p1 = paint(col, p, blur=(1 - p) * 3.25)
            if IMPACT <= f < IMPACT + 5.5:
                p1.setBlendMode(sk.BlendMode.kDifference)
            return p1
        # A narrow, traveling transfer of color passes through the word.
        dye = fast(f, 132 + n * 6, 154 + n * 6)
        swash = 1 - smooth(f, 186 + n * 3, 218 + n)
        pigment = grad((center - 64, 18), (center + 67, -60), inks[0], inks[1], inks[2])
        c.drawPath(glyph, letter_paint())
        if f < 225 and dye * swash > .001:
            c.drawPath(glyph, paint(pigment, dye * swash))
        if dot:
            c.save()
            lead = arc(f, (0, 0), (85, 0), (97, -21), (119, -1), (125, 6),
                       (137, -12), (168, -23), (179, -19), (205, -6), (223, 0),
                       (228, 12), (241, -12), (261, 0))
            c.translate(277 - lift * 16., -49 + lead)
            c.rotate(178 * smooth(t, 127, 220))
            c.translate(-277, 49)
            c.drawPath(dot, letter_paint())
            if f < 225 and dye * swash > .001:
                c.drawPath(dot, paint(inks[4], dye * swash))
            c.restore()
        c.restore()


def bezier(c, points, shade, breadth):
    """A tapered stroke drawn on both sides of the ballistic path."""
    if len(points) < 3 or breadth < .01:
        return
    p = np.array(points, np.float32)
    norm = np.gradient(p, axis=0)[:, ::-1] * [-1., 1.]
    norm /= np.maximum(1e-4, np.sqrt(np.sum(norm ** 2, axis=1)))[:, None]
    k = np.linspace(0., 1., len(p))
    r = np.sin(pi * k) * np.power(.18 + k, 1.48) * breadth
    side = norm * r[:, None]
    path = sk.Path().addPoly(list(map(tuple, np.vstack([p - side, (p + side)[::-1]]).tolist())), True)
    c.drawPath(path, paint(shade))


def streaks(c, f, inks):
    # Three gestures from the same pen. Their heads travel with the word.
    k = smooth(f, 126, 145) * (1. - smooth(f, 189, 221))
    if k <= 0.001:
        return
    for j in range(3):
        start = (124, 126, 132)[j]
        end = (201, 202, 205)[j]
        waist = (6., 24., 11.)[j]
        back = start + (end - start - 1) * smooth(f, 160, 221)
        front = min(end, f - (6, 9, 14)[j])
        if front < back:
            continue
        points = []
        for i in range(70):
            t = back + i * (front - back) / 69
            s = (t - start) / (end - start)
            x, y = pose(t)[:2]
            x += (-31, -15, 2)[j] + sin(pi * s) * 43 - 33. * j
            y += sin(pi * s) * (382. - 21 * j) + (9 * j - 5)
            points.append((x, y))
        tone = grad((402, 481), (1040, 381), inks[0], inks[1], inks[2], inks[3])
        bezier(c, points, [inks[4], tone, inks[2]][j], waist * k)


def ground(c, f, inks):
    if 98 < f < 153 or 191 < f < 231:
        x = arc(f, (90, 569), (123, 497), (146, 606), (189, 1070), (225, 960))
        impact = 125 if f < 153 else 226
        a = (1. - min(1., abs(f - impact) / 31.)) ** 1.35
        width = 203 + (1 - a) * 189 + (impact == 226) * 93
        floor = 798 if f < 153 else 767
        c.drawOval(sk.Rect.MakeXYWH(x - width, floor - 8, 2 * width, 15),
                   paint(inks[0], .19 * a, blur=14 + (1. - a) * 19))
        if f < 153 and f > 122:
            # First impact – a pair of dry, out-flying ticks.
            v = part(f, 122, 147)
            q = fast(v, 0, 1)
            for s in (-1, 1):
                for i in range(4):
                    width = 3. * (4 - i) * (1 - v)
                    if width > .1:
                        h = (13 + 36 * i) * q - 49 * v * v
                        a = 183. + 165. * q
                        b = a + 37. * (sin(v * pi) ** .5 if v < 1 else 0)
                        c.drawLine(x + a * s, floor - h, x + b * s, floor - h - 4.5 * i,
                                   paint(inks[4 if i == 1 else 2], width=width))


@lru_cache(maxsize=3)
def plate(palette, warm):
    """Press a sheet of pigment between two glass plates and pull outward.

    A single mask joins each jet to the center. This matters when an arc
    comes free. There should be no seams where the ingredients overlap.
    """
    r = np.random.default_rng(5993 if warm else 9325)
    w, h = 2464, 1536
    m = np.zeros((h, w), np.uint8)

    def xy(x, y):
        return round(w / 2 + x * 1.25), round(h / 2 + y * 1.25)

    def dot(x, y, d, ink=255):
        cv.circle(m, xy(x, y), max(1, round(d * 1.25)), ink, -1, cv.LINE_AA)

    cv.ellipse(m, xy(0, 0), (540, 245 if warm else 240), -5, 0, 360, 255, -1, cv.LINE_AA)
    for i in range(72):
        t = i * 2 * pi / 72
        dot(383 * cos(t), 140 * sin(t) - 25 * cos(t),
            42 + (34 if warm else 26) * r.random() ** .5)
    # Directed jets. The smaller number is the radius of the root.
    if warm:
        jets = [(-845, -138, 82), (-709, -315, 72), (-420, -294, 91),
                (-338, -427, 64), (-197, -272, 44), (15, -350, 73),
                (401, -451, 83), (644, -396, 97), (800, -252, 92),
                (796, 125, 70), (705, 255, 54), (545, 320, 66),
                (188, 346, 73), (-231, 303, 52), (-542, 366, 54),
                (-708, 301, 102), (-811, 217, 51)]
    else:
        jets = [(-829, -220, 62), (-552, -297, 65), (-415, -373, 68),
                (-48, -260, 56), (242, -305, 62), (483, -370, 45),
                (681, -281, 96), (858, -102, 98), (696, 43, 76),
                (815, 208, 72), (560, 258, 104), (399, 301, 67),
                (236, 242, 84), (-168, 300, 82), (-341, 352, 54),
                (-670, 258, 70), (-846, 213, 53), (-906, -9, 77)]
    for j, (xx, yy, d) in enumerate(jets):
        angle = np.arctan2(1.7 * yy, xx)
        x0, y0 = 322 * cos(angle), 116 * sin(angle)
        mx, my = r.normal(0, 53), r.normal(0, 33)
        for k in range(5):
            thin = k > 0
            x1 = xx * (r.uniform(.67, 1.14) if thin else 1.)
            y1 = yy * (r.uniform(.76, 1.21) if thin else 1.)
            bulge = r.uniform(1, 5) if thin else r.uniform(4.2, 15)
            sx = mx + k * r.normal(0, 7)
            sy = my + k * r.normal(0, 8)
            size = d * (r.uniform(.16, .59) if thin else 1.)
            power = r.uniform(1.6, 2.8)
            detachment = r.uniform(.71, 1.08) if thin else r.uniform(.87, 1.07)
            for u in np.linspace(0, 1, 176):
                # Attenuate at the neck and accumulate dye just before separation.
                x = x0 + u * (x1 - x0) + sx * sin(pi * u)
                y = y0 + u * (y1 - y0) + sy * sin(pi * u)
                radius = size * ((1. - u) ** power +
                                 .25 * exp(-((u - .53) / .155) ** 2))
                radius += bulge * exp(-((u - .94) / .033) ** 2)
                if u < detachment and radius > 1.1:
                    dot(x, y, radius + .6)
            dot(x1, y1, bulge * r.uniform(.6, 1.2))
            if k % 2:
                for _ in range(6):
                    dot(x1 + r.normal(0, 26), y1 + r.normal(0, 18), r.uniform(1., 3.4))
    m = cv.GaussianBlur(m, (0, 0), 2.6)
    xx = np.arange(w, dtype="float32")[None, :]
    yy = np.arange(h, dtype="float32")[:, None]

    def noise(x, y):
        return cv.resize(r.standard_normal((y, x), dtype="float32"), (w, h),
                         interpolation=cv.INTER_CUBIC)

    def domain():
        return (noise(12, 8) * 18 + noise(25, 16) * 11 + noise(64, 40) * 4 +
                noise(173, 131) * 1.7 + noise(587, 382) * .75)
    dx, dy = domain(), domain()
    u = xx - w * .5 + dx
    v = yy - h * .5 + dy
    # Subtle transverse undulation keeps the pigments attached to the edge.
    field = cv.remap(m, xx + dx, yy + dy, cv.INTER_LINEAR).astype("float32")
    alpha = np.clip((field - 78) * 4, 0, 255).astype("uint8")
    radius = np.hypot(u / 722, v / 404)
    a = np.arctan2(v, u) + .008 * noise(117, 81) + .072 * noise(9, 9)
    b = a * 16 + radius * 2. + .24 * np.sin(33 * a + radius * 7)
    strands = a * 64 + 2.55 * np.sin(b)
    value = .17 * np.sin(b) + .107 * np.sin(strands) + .044 * np.cos(3 * strands)
    value += .035 * np.sin(8 * strands) + .11 * noise(8, 7) + .048 * noise(184, 145)
    value = .17 + .344 * radius + value * np.clip(.12 + 1.12 * radius, 0., 1.)
    value += noise(w, h) * .047
    value += np.clip(1. - np.abs(field - 162) / 46., 0, 1) * .37
    stops = (palette[0], palette[4], palette[4], palette[5], "FFF5C9") if warm else (
        palette[0], palette[1], palette[2], palette[3], "D9F9FF")
    strips = np.array([list(bytes.fromhex(h)) for h in stops], "f")
    palette256 = cv.resize(strips[None], (256, 1), interpolation=cv.INTER_LINEAR)[0]
    rgba = cv.cvtColor(palette256[np.clip(value * 242, 0, 255).astype("uint8")].astype("uint8"),
                       cv.COLOR_RGB2RGBA)
    rgba[:, :, 3] = alpha
    return cv.cvtColor(rgba, cv.COLOR_RGBA2mRGBA)


@lru_cache(maxsize=1)
def lattice():
    ys, xs = np.mgrid[0:124, 0:200].astype(np.float32)
    return (((xs + .5) / 200 - .5) * 1971.2, ((ys + .5) / 124 - .5) * 1228.8)


@lru_cache(maxsize=2)
def drops(warm):
    r = np.random.default_rng(11 if warm else 32)
    a = r.uniform(0, 2 * pi, 701)
    speed = r.normal(1, .289, len(a))
    return (np.cos(a) * speed * 629, np.sin(a) * speed * 365,
            r.random(len(a)) ** 4 * 3.25 + .8, r.random(len(a)))


def flourish(c, t, inks, layer):
    age = t - (.63 if layer == 0 else 0)
    if age <= 0.001:
        return
    warm = layer == 0
    x, y = lattice()
    lead = fast(age, 0, 19. if warm else 17., 4.65)
    a = smooth(age, 4, 64)
    b = 1. - exp(-age * .068)
    radius = (x / 725) ** 2 + (y / 445) ** 2
    drag = radius * (.146 * (1 - b) - .025 * a)
    theta = np.arctan2(y, x)
    u = x * (.988 + .037 * b - drag)
    v = y * (.947 + .085 * a - drag)
    u += 14. * np.sin(theta * 9 + b * 4.) * (y / 313.) + radius * 21 * sin(age * .06)
    v += 9 * np.cos(theta * 14 + b * 2) * (x / 761.) + radius * 28 * (a - .4)
    if warm:
        u += a * 67
        v -= b * 22
    # Inverse the screen displacement once on a coarse grid. Draw the
    # resulting plate at the output resolution so subpixel samples remain cheap.
    matrix = c.getTotalMatrix()
    screen = min(1., (abs(matrix.getScaleX()) + abs(matrix.getSkewX())) * lead)
    w, h = max(6, round(2464 * screen)), max(4, round(1536 * screen))
    uv = cv.merge([1231.5 + 1.25 * (x + (x - u)), 767.5 + 1.25 * (y + (y - v))])
    grid = cv.resize(uv, (w, h), interpolation=cv.INTER_CUBIC)
    texture = cv.remap(plate(inks, warm), grid, None, cv.INTER_LINEAR)
    image = sk.Image.fromarray(texture, colorType=sk.kRGBA_8888_ColorType,
                               alphaType=sk.kPremul_AlphaType, copy=False)
    area = sk.Rect.MakeXYWH(-985.6 * lead, -614.4 * lead, 1971.2 * lead, 1228.8 * lead)
    c.drawImageRect(image, area, sk.SamplingOptions(sk.FilterMode.kLinear))
    if age < .9:
        return
    x, y, radii, phase = drops(warm)
    throw = fast(age, .9, 27., 4.4) + .0047 * age
    xx = x * throw + 18 * phase
    yy = y * throw + .018 * age * age * (phase + .3)
    radii = radii * smooth(age, 1., 6.) * (1. - .63 * smooth(age, 12, 72))
    batch = [sk.Path() for _ in range(3)]
    for x, y, r, s in zip(xx.tolist(), yy.tolist(), radii.tolist(), phase.tolist()):
        if r < .34 or abs(x) > 1024 or abs(y) > 871:
            continue
        m = 1 + .9 * (1 - b)
        batch[int(3 * s)].addOval(sk.Rect.MakeXYWH(x - r * m, y - r, 2 * r * m, 2 * r))
    for p, idx in zip(batch, (4, 4, 5) if warm else (0, 1, 2)):
        c.drawPath(p, paint(inks[idx]))


def draw(c, f, ink="Cobalt", backdrop=True):
    """Draw on a Skia canvas. f can be a fractional frame for shutter sampling."""
    if ink not in INKS:
        raise ValueError(f"Unknown ink {ink!r}, choose one of {', '.join(INKS)}")
    inks = INKS[ink]
    if backdrop:
        c.clear(color(PAPER))
    if f < 106:
        text(c, f, inks)
    ground(c, f, inks)
    if 128 <= f < 221:
        streaks(c, f, inks)
    if f >= IMPACT:
        c.save()
        c.translate(*pose(f)[:2])
        for layer in range(2):
            flourish(c, f - IMPACT, inks, layer)
        c.restore()
    fly(c, f, inks)
