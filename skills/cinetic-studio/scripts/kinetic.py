"""Small tools for shaped, moving display text and short, local pixel exchanges.

Use one time unit throughout, and output pixels after layout. Requires lettering.py,
Skia, HarfBuzz and NumPy. Keep interactive state and creative choices in the film.
"""

import math
import operator
import re
from dataclasses import dataclass

import numpy as np
import skia as sk

import lettering as lt


def _check(*values):
    if not all(math.isfinite(v) for v in values):
        raise ValueError("Use finite coordinates and times.")


def _ease(x):
    # Fast front, long release. Continuous velocity at both ends.
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 4 * (1.0 + 4.0 * x)


def title(file, text, *, size=116, frame=(1920, 1080), center=(0.5, 0.5), margin=0.09,
          tracking=0.0, axes=None):
    """Shape and optically center one editorial line. Never shrink it silently.

    Size is in em pixels at a short edge of 1080. The center and margin are
    fractions of each dimension. For a live control use lettering.shape instead.
    """
    w, h = frame
    x, y = center
    _check(w, h, x, y, margin, size, tracking)
    if min(w, h, size) <= 0 or not 0 <= margin < 0.5 or not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError("Check size, center, frame and safe margins.")
    line = lt.shape(file, text, tracking=tracking, axes=lt.check_face(file, axes))
    run = line.place(size * min(w, h) / 1080, w * x, h * y, align=0.5, center_ink=True)
    if not run.fits((w * margin, h * margin, w * (1 - margin), h * (1 - margin))):
        raise ValueError("Display ink leaves the safe area. Rephrase or stage two successive reads.")
    return run


@dataclass(frozen=True)
class Word:
    """One already-shaped group, its translation and its independent arrival."""

    ink: lt.Ink
    dx: float
    phase: float

    @property
    def box(self):
        l, t, r, b = self.ink.ink
        return (l + self.dx, t, r + self.dx, b)

    def draw(self, canvas, color, *, lift=0, blur=0, accent=None, mask=False):
        """Vertical reveal in its own slot. A brief tint sharpens to the final ink.

        lift and blur sigma are output pixels at this layer's scale. Pass ARGB
        integers. Use the exposed ink and dx directly for other movement.
        """
        _check(lift, blur)
        if blur < 0:
            raise ValueError("Blur sigma must be nonnegative.")
        if self.phase <= 0:
            return
        l, t, r, b = self.ink.ink
        rem = 1 - self.phase
        sigma = blur * rem
        paint = sk.Paint(AntiAlias=True, Color=color)
        if accent is not None and rem > 0:
            edge = l + (r - l) * self.phase
            spread = max(1.0, min((r - l) * 0.45, b - t))
            edge += (self.phase * 2 - 1) * spread
            paint.setShader(sk.GradientShader.MakeLinear(
                [(edge - spread, 0), (edge + spread, 0)], [color, accent]
            ))
        if sigma > 0.15:
            paint.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, sigma))
        canvas.save()
        try:
            canvas.translate(self.dx, 0)
            if mask:
                pad = max(2.0, 3 * sigma)
                canvas.clipRect(sk.Rect.MakeLTRB(l - pad, t - 1, r + pad, b + 1), doAntiAlias=True)
            canvas.translate(0, lift * rem)
            canvas.drawPath(self.ink.path, paint)
        finally:
            canvas.restore()


class Phrase:
    """Place words once. Animate only the space needed by each incoming group.

    groups partitions the text in reading order. Breaks must occur at word
    boundaries. Keep a single script and direction. Include punctuation.
    """
    def __init__(self, run, groups=None):
        words = run.text.split()
        grouping = words if groups is None else list(groups)
        if (not grouping or not all(isinstance(s, str) and s.strip() for s in grouping)
                or [w for s in grouping for w in s.split()] != words):
            raise ValueError("Each group must cover its words exactly once, in reading order.")
        spans = [m.span() for m in re.finditer(r"\S+", run.text)]
        parts, widths, j = [], [], 0
        center = run.anchor()[0]
        a, b = math.inf, -math.inf
        for group in grouping:
            i = j
            j += len(group.split())
            start, end = spans[i][0], spans[j - 1][1]
            path = sk.Path()
            pieces = [p for p in run.clusters if start <= p.start < end]
            if not pieces:
                raise ValueError("One of the requested groups has no ink.")
            for p in pieces:
                if p.start + len(p.text) > end:
                    raise ValueError("Keep the full shaping cluster in one group.")
                path.addPath(p.path)
            origin = min(p.left for p in pieces)
            width = max(p.left + p.advance for p in pieces) - origin
            item = lt.Ink(path, origin, run.baseline, width, run.text[start:end], start)
            parts.append(item)
            l, _, r, _ = item.ink
            a, b = min(a, l), max(b, r)
            widths.append(center - (a + b) / 2)
        self.parts, self.shifts = tuple(parts), tuple(widths[:-1] + [0.0])
        self.run = run

    def at(self, t, starts, *, duration, lead=0.0, move=None):
        """Return Word objects. starts are the beginnings of visible entrances.

        Motion of the old type starts lead time units earlier. duration may be a
        scalar or a sequence, move is the re-centering duration. Overlap is valid.
        """
        count = len(self.parts)
        times = tuple(starts)
        lengths = (duration,) * count if np.isscalar(duration) else tuple(duration)
        move = max(lengths, default=0) if move is None else move
        _check(t, lead, move, *times, *lengths)
        if (len(times) != count or len(lengths) != count or move <= 0 or lead < 0
                or min(lengths) <= 0 or any(b < a for a, b in zip(times, times[1:]))):
            raise ValueError("Provide one ordered onset and positive duration per group.")
        shift = self.shifts[0]
        for j in range(1, count):
            p = _ease((t + lead - times[j]) / move)
            shift += (self.shifts[j] - self.shifts[j - 1]) * p
        return tuple(Word(part, shift, _ease((t - a) / d))
                     for part, a, d in zip(self.parts, times, lengths))


def divide(canvas, run, paint, gap, *, origin=None, normal=(1.0, 0.0), slide=0.0):
    """Cut through ink, moving the halves along a normal and its tangent.

    Draw the next material first. Positive gap is the total perpendicular
    opening, slide the relative distance along the cut. For a gap between
    complete words lay them out individually with motion.row instead.
    """
    a, b = normal
    x, y = origin if origin is not None else run.anchor()
    _check(gap, slide, a, b, x, y)
    length = math.hypot(a, b)
    if length <= 0 or gap < 0:
        raise ValueError("Choose a nonzero normal and a nonnegative gap.")
    if gap == slide == 0:
        canvas.drawPath(run.path, paint)
        return
    a, b = a / length, b / length
    l, t, r, bottom = run.ink
    radius = math.hypot(max(abs(x - l), abs(x - r)), max(abs(y - t), abs(y - bottom))) + 4
    for sign in (-1, 1):
        clip = sk.Path()
        clip.addPoly([(x + radius * (u * a - v * b), y + radius * (u * b + v * a))
                      for u, v in ((0, -1), (sign, -1), (sign, 1), (0, 1))], True)
        canvas.save()
        try:
            canvas.translate(sign * (gap * a - slide * b) / 2,
                             sign * (gap * b + slide * a) / 2)
            canvas.clipPath(clip, doAntiAlias=True)
            canvas.drawPath(run.path, paint)
        finally:
            canvas.restore()


def roll(canvas, old, new, progress, paint, *, next_paint=None, down=False, pad=2):
    """Exchange words in one shared horizontal slot. Progress is an eased phase.

    Lay out both words around the same point or baseline. The union of the ink
    boxes is the slot. Keep other ink out of this union until the roll is done.
    """
    _check(progress, pad)
    if pad < 1:
        raise ValueError("Allow at least one pixel of antialias padding.")
    second = paint if next_paint is None else next_paint
    if progress <= 0 or progress >= 1:
        canvas.drawPath(old.path if progress <= 0 else new.path, paint if progress <= 0 else second)
        return
    l, t, r, b = old.ink
    L, T, R, B = new.ink
    x, y, X, Y = min(l, L) - pad, min(t, T) - pad, max(r, R) + pad, max(b, B) + pad
    step = (1 if down else -1) * (Y - y)
    canvas.save()
    try:
        canvas.clipRect(sk.Rect.MakeLTRB(x, y, X, Y), doAntiAlias=True)
        canvas.translate(0, step * progress)
        canvas.drawPath(old.path, paint)
        canvas.translate(0, -step)
        canvas.drawPath(new.path, second)
    finally:
        canvas.restore()


class PixelPass:
    """A moving band of local detail loss that hands one image to the next.

    Precompute on a tight crop of two registered static plates. The field orders
    individual cells. A fixed per-cell offset keeps the front stable through
    shutter samples. RGB or premultiplied RGBA in the same working space.
    """
    def __init__(self, old, new, order, *, cell=12, jitter=0.08, seed=0):
        self.old = np.array(old, copy=True)
        self.new = np.array(new, copy=True)
        cell = operator.index(cell)
        if (self.old.shape != self.new.shape or self.old.ndim != 3 or self.old.shape[-1] not in (3, 4)
                or self.old.dtype != self.new.dtype or self.old.dtype.kind not in "uf"
                or self.old.dtype.kind == "u" and self.old.dtype.itemsize > 2
                or min(self.old.shape) < 1 or cell < 1):
            raise ValueError("Use matching, nonempty float, uint8 or uint16 RGB(A) plates and cell >= 1.")
        h, w = self.old.shape[:2]
        field = np.asarray(order, dtype=np.float64)
        if (field.shape != (h, w) or not np.isfinite(field).all() or not 0 <= jitter <= 1
                or not np.isfinite(self.old).all() or not np.isfinite(self.new).all()):
            raise ValueError("Provide finite plates, a matching 2D order field and jitter in [0,1].")
        # Sum in double precision even for 16-bit plates, including partial edges.
        self.y = np.arange(0, h, cell)
        self.x = np.arange(0, w, cell)
        area = np.outer(np.diff(np.r_[self.y, h]), np.diff(np.r_[self.x, w])).astype(np.float32)

        def grid(a):
            y = np.add.reduceat(a, self.y, axis=0, dtype=np.float64)
            z = np.add.reduceat(y, self.x, axis=1)
            if a.ndim == 2:
                return z / area
            return (z / area[..., None]).astype(np.result_type(a.dtype, np.float32))

        self.a, self.b = grid(self.old), grid(self.new)
        cells = grid(field)
        span = np.ptp(cells)
        if span:
            cells = (cells - cells.min()) / span
        else:
            cells.fill(0.5)
        if jitter:
            cells += np.random.default_rng(seed).uniform(-jitter, jitter, cells.shape)
        self.order = np.clip(cells, 0, 1).astype(np.float32)
        self.sy = np.arange(h) // cell
        self.sx = np.arange(w) // cell

    def at(self, progress, *, width=0.25):
        """Return a fresh image at phase [0,1]. Width controls the moving band."""
        _check(progress, width)
        if not 0 < width <= 1:
            raise ValueError("Use a band width in (0,1].")
        if progress <= 0:
            return self.old.copy()
        if progress >= 1:
            return self.new.copy()
        p = (progress - width * 0.5 - (1 - width) * self.order) / width
        i = self.sy[:, None], self.sx[None, :]
        dest = p >= 0
        src = np.where(dest[i][..., None], self.new, self.old)
        active = np.abs(p) < 0.5
        if not active.any():
            return src
        # The source switches once at its coarsest level. Only blend cell
        # means across the seam. The two readable images never double up.
        u = np.clip(0.5 + p[..., None] * 4, 0, 1)
        value = self.a + (self.b - self.a) * u
        amt = np.clip(1.35 - 2.7 * np.abs(p), 0, 1)
        amt *= amt * (3 - 2 * amt)
        pixel = active[i]
        m = amt[i][pixel, None]
        out = src[pixel] * (1 - m) + value[i][pixel] * m
        if src.dtype.kind == "u":
            out = np.clip(np.rint(out), 0, np.iinfo(src.dtype).max)
        src[pixel] = out
        return src
