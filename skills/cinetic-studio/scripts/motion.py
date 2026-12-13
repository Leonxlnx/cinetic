"""Small renderer-independent primitives for an original launch film.

Use output pixels for layout, matching units for time and flat vector paths for
contour changes. NumPy is the only dependency. No presets or built-in assets.
"""

import math
import operator
from dataclasses import dataclass

import numpy as np


def _finite(*items):
    if not all(math.isfinite(x) for x in items):
        raise ValueError("Use finite coordinates and times.")


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (10 + x * (6 * x - 15))


@dataclass(frozen=True)
class Span:
    """Visible horizontal bounds and the translation to apply to the original ink."""

    left: float
    right: float
    dx: float

    @property
    def center(self):
        return (self.left + self.right) / 2

    @property
    def width(self):
        return self.right - self.left


def row(items, center, gap=0, *, safe=None):
    """Fit measured runs and image widths on one axis. Keep the existing baseline.

    Each item is a width or an object's four .ink bounds (e.g. lettering.Placed).
    A tuple (left, top, right, bottom) is also accepted. Use separate widths for
    apertures. gap can be a number or one value per space. Pass safe=(left,right)
    to reject overflows. Return a Span for each item, in the supplied visual order.
    """
    bounds = []
    for item in items:
        v = getattr(item, "ink", item)
        if np.isscalar(v):
            a, b = 0.0, float(v)
        else:
            a, _, b, _ = map(float, v)
        _finite(a, b)
        if a > b:
            raise ValueError("Ink bounds are inverted.")
        bounds.append((a, b))
    if not bounds:
        raise ValueError("Supply at least one width or visible run.")
    gaps = [float(gap)] * (len(bounds) - 1) if np.isscalar(gap) else list(map(float, gap))
    _finite(center, *gaps)
    if len(gaps) != len(bounds) - 1 or any(g < 0 for g in gaps):
        raise ValueError("Supply one nonnegative gap for each adjacent pair.")
    width = math.fsum([b - a for a, b in bounds] + gaps)
    pos = center - width / 2
    if safe is not None:
        lo, hi = safe
        _finite(lo, hi)
        if pos < lo - 1e-6 or pos + width > hi + 1e-6:
            raise ValueError("The row overflows. Shorten the line or revise the image size.")
    result = []
    for (a, b), delta in zip(bounds, gaps + [0.0]):
        result.append(Span(pos, pos + (b - a), pos - a))
        pos = result[-1].right + delta
    return tuple(result)


@dataclass(frozen=True)
class Exchange:
    """An available width, discrete content switch and independent entry and exit progress."""

    width: float
    new: bool
    prepare: float
    resolve: float


def exchange(t, times, old, new, *, clearance=0.0, latch=None):
    """Change one item without horizontally squashing it or overlapping its neighbors.

    times=(start,contact,finish). The available space grows to accommodate both
    states before the cut and releases afterward. The old/new decision can use
    an integer shutter center (latch) while the layout uses the subframe time.
    """
    a, b, c = times
    latch = t if latch is None else latch
    _finite(a, b, c, t, latch, old, new, clearance)
    if not a < b < c or min(old, new, clearance) < 0:
        raise ValueError("Order start < contact < finish and use nonnegative widths.")
    peak = max(old, new) + clearance
    before, after = _ease((t - a) / (b - a)), _ease((t - b) / (c - b))
    w = old + (peak - old) * before + (new - peak) * after
    return Exchange(max(w, new if latch >= b else old), latch >= b, before, after)


def sweep(t, arrivals, duration, *, attack=0.5):
    """Independent phases at specified arrival times, with controllable peak speed.

    Phase is zero until arrival minus duration, one from arrival onward.
    The two quadratic segments share velocity at the peak. Times may be arrays.
    """
    stops = np.asarray(arrivals, dtype=float)
    length = np.asarray(duration, dtype=float)
    _finite(t, attack)
    if (
        not 0 < attack < 1
        or not np.isfinite(stops).all()
        or not np.isfinite(length).all()
        or (length <= 0).any()
    ):
        raise ValueError("Choose finite arrivals, positive durations and an interior peak.")
    x = np.clip(1 + (t - stops) / length, 0.0, 1.0)
    return np.where(x < attack, x * x / attack, 1 - (1 - x) ** 2 / (1 - attack))


class Polyline:
    """Move by distance along a drawn edge. Cache once for a fixed path.

    Use a sampled curve in output pixels. Preserve the true corners. For a curve
    that changes shape, rebuild from the evaluated geometry at each shutter time.
    """

    def __init__(self, points, *, closed=False):
        pts = np.array(points, dtype=float, copy=True)
        if pts.ndim != 2 or pts.shape[1] != 2 or not np.isfinite(pts).all():
            raise ValueError("Supply finite (x, y) pairs.")
        if closed and len(pts) > 1 and np.array_equal(pts[0], pts[-1]):
            pts = pts[:-1]
        if len(pts) < (3 if closed else 2):
            raise ValueError("Give an open line two points or a closed loop at least three.")
        self.closed = bool(closed)
        self.points = np.vstack((pts, pts[0])) if closed else pts
        self.points.setflags(write=False)
        delta = np.diff(self.points, axis=0)
        step = np.hypot(delta[:, 0], delta[:, 1])
        self.distances = np.r_[0.0, np.cumsum(step)]
        if not np.isfinite(self.distances).all() or (np.diff(self.distances) < 1e-8).any():
            raise ValueError("Remove zero length edges and check the coordinate scale.")
        self.distances.setflags(write=False)
        self.length = float(self.distances[-1])

    def at(self, distance):
        """One distance or an array. Return matching (x, y) points. Only loops wrap."""
        s = np.asarray(distance, dtype=float)
        if not np.isfinite(s).all():
            raise ValueError("Distances must be finite.")
        if self.closed:
            s = s % self.length
        elif (s < -1e-8).any() or (s > self.length + 1e-8).any():
            raise ValueError("Extend the path or keep the anchor inside its length.")
        return np.stack([np.interp(s, self.distances, x) for x in self.points.T], axis=-1)

    def pose(self, distance, footprint, *, offset=0):
        """Return (..., 3) positions and headings, in pixels and radians.

        The angle spans a physical width on the curve, clipped at open ends.
        Positive offsets are on the right when moving forward in screen space.
        Distances, widths and offsets can broadcast. Re-evaluate the angle for
        each exposure or unwrap a sequence before interpolating its rotations.
        """
        s, w, d = np.broadcast_arrays(
            *[np.asarray(a, dtype=float) for a in (distance, footprint, offset)]
        )
        if not np.isfinite(w).all() or (w <= 0).any() or not np.isfinite(d).all():
            raise ValueError("Use finite offsets and positive finite footprints.")
        if self.closed and (w >= self.length).any():
            raise ValueError("Choose a footprint shorter than one lap.")
        origin = self.at(s)
        a, b = s - w / 2, s + w / 2
        if not self.closed:
            a = np.maximum(0, a)
            b = np.minimum(self.length, b)
        chord = self.at(b) - self.at(a)
        x, y = chord[..., 0], chord[..., 1]
        norm = np.hypot(x, y)
        if (norm < 1e-8).any():
            raise ValueError("The footprint doubles back on itself. Choose a smaller span.")
        return np.stack(
            (origin[..., 0] - d * y / norm, origin[..., 1] + d * x / norm, np.arctan2(y, x)),
            axis=-1,
        )


def quad_gap(one, two):
    """Signed separation of convex projected bounds. Positive is clear, negative is overlap.

    Each argument is (..., 4, 2) in perimeter order, e.g. stage.Pose.corners().
    Returns the Euclidean clearance or the negative minimum translation needed
    to separate the two boxes. Checks geometry, not the transparency of the ink.
    """
    a, b = (np.asarray(q, dtype=float) for q in (one, two))
    for q in (a, b):
        if q.shape[-2:] != (4, 2) or not np.isfinite(q).all():
            raise ValueError("Use four finite screen points per shape.")
        d = np.roll(q, -1, axis=-2) - q
        e = np.roll(d, -1, axis=-2)
        turn = d[..., 0] * e[..., 1] - d[..., 1] * e[..., 0]
        if not ((turn > 1e-10).all(axis=-1) | (turn < -1e-10).all(axis=-1)).all():
            raise ValueError("Provide convex quadrilaterals in perimeter order.")
    a, b = np.broadcast_arrays(a, b)
    # Edge normals cover intersection and vertex-to-edge distance. A shortest
    # segment between two corners may have a direction parallel to neither.
    lines = np.concatenate(
        [np.roll(q, -1, axis=-2) - q for q in (a, b)], axis=-2
    )
    normals = lines[..., ::-1] * [-1, 1]
    between = (a[..., :, None, :] - b[..., None, :, :]).reshape(a.shape[:-2] + (16, 2))
    axes = np.concatenate((normals, between), axis=-2)
    lengths = np.hypot(axes[..., 0], axes[..., 1])
    axes = axes / np.where(lengths > 0, lengths, 1)[..., None]
    origin = a[..., :1, :]
    pa, pb = ((q - origin) @ axes.swapaxes(-1, -2) for q in (a, b))
    gap = np.maximum(
        pa.min(axis=-2) - pb.max(axis=-2),
        pb.min(axis=-2) - pa.max(axis=-2),
    )
    return np.max(np.where(lengths > 0, gap, -np.inf), axis=-1)


def _poly(path):
    p = np.asarray(path, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or not np.isfinite(p).all():
        raise ValueError("Give each outline as finite (x, y) pairs.")
    if len(p) > 1 and np.array_equal(p[0], p[-1]):
        p = p[:-1]
    if len(p) < 3 or (np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1) < 1e-8).any():
        raise ValueError("Use at least three distinct corners, with no zero-length edges.")
    return p


def area(points):
    """Signed area of one closed loop. Screen and mathematical winding have opposite signs."""
    p = np.asarray(points, dtype=float)
    q = np.roll(p, -1, axis=0)
    return float((p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum()) * 0.5


def _walk(p, pins, direction):
    """Build sectors including both endpoints. A single seam traverses the whole outline."""
    steps = [((j - i) * direction) % len(p) for i, j in zip(pins, pins[1:] + pins[:1])]
    if len(steps) == 1:
        steps = [len(p)]
    if not steps or min(steps) < 1 or sum(steps) != len(p):
        raise ValueError("Visit the pins once, in contour order, in both outlines.")
    return [p[(i + direction * np.arange(n + 1)) % len(p)] for i, n in zip(pins, steps)]


def _dist(p):
    u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return u / u[-1]


@dataclass(frozen=True)
class Contour:
    """Precomputed vectors with the same vertex order and exact endpoint silhouettes."""

    start: np.ndarray
    stop: np.ndarray
    pins: tuple

    def at(self, phase):
        """One float in [0,1] or per-vertex phases, for a traveling change."""
        p = np.asarray(phase, dtype=float)
        if (
            (p.ndim and p.shape != (len(self.start),))
            or not np.isfinite(p).all()
            or (p < 0).any()
            or (p > 1).any()
        ):
            raise ValueError("Use a phase in [0,1], shared or one per vertex.")
        return (1 - p[..., None]) * self.start + p[..., None] * self.stop

    def arc(self):
        """Normalized distance on the start contour for assigning a phase delay."""
        return _dist(np.vstack((self.start, self.start[0])))[:-1]


def contour(start, stop, pins=((0, 0),), *, spacing=None):
    """Pair two simple flat outlines at authored landmarks, retaining all corners.

    pins are (start vertex, stop vertex) pairs listed in start traversal order.
    A reversed destination is walked backwards automatically. Each pin partitions
    the contours into matched arcs. Optional maximum sample spacing is in pixels.
    Use separate contours for holes. Check for self-intersection in intermediate poses.
    """
    a, b = _poly(start), _poly(stop)
    aa, bb = area(a), area(b)
    if min(abs(aa), abs(bb)) < 1e-8:
        raise ValueError("Use loops with nonzero area.")
    pins = tuple((operator.index(i), operator.index(j)) for i, j in pins)
    if not pins or any(not 0 <= i < len(a) or not 0 <= j < len(b) for i, j in pins):
        raise ValueError("Provide at least one valid pair of landmark indices.")
    if spacing is not None and not 0 < spacing < math.inf:
        raise ValueError("Use positive sample spacing.")
    one = _walk(a, [i for i, _ in pins], 1)
    two = _walk(b, [j for _, j in pins], 1 if aa * bb > 0 else -1)
    start_pts, stop_pts, offsets = [], [], []
    count = 0
    for p, q in zip(one, two):
        offsets.append(count)
        ua, ub = _dist(p), _dist(q)
        knots = np.unique(np.r_[ua, ub])
        if spacing is not None:
            longest = max(np.linalg.norm(np.diff(v, axis=0), axis=1).sum() for v in (p, q))
            n = math.ceil(longest / spacing)
            if n > 1_000_000:
                raise ValueError("Use coarser spacing.")
            knots = np.unique(np.r_[knots, np.linspace(0, 1, n + 1)])

        # Each sector's last point is the next sector's first point.
        def sample(v, u, targets):
            return np.stack([np.interp(targets, u, x) for x in v.T], axis=1)

        # Fractions computed along nearly identical paths can be a few ulps apart.
        cuts = knots[:-1][np.diff(knots) > 1e-12]
        start_pts.append(sample(p, ua, cuts))
        stop_pts.append(sample(q, ub, cuts))
        count += len(cuts)
    return Contour(np.vstack(start_pts), np.vstack(stop_pts), tuple(offsets))


def center_mark(rectangles, frame=(1920, 1080), *, optical=(0, 0), margin=0.08):
    """Return a single translation for the visible union of the entire final lockup.

    Use tight ink bounds including final transforms, excluding transparent artboard
    padding. Each rectangle is left, top, right, bottom. margin is a fraction of
    each frame dimension. optical applies to the whole group after centering.
    """
    boxes = np.asarray(list(rectangles), dtype=float)
    w, h = frame
    x, y = optical
    _finite(w, h, x, y, margin)
    if (
        min(w, h) <= 0
        or not 0 <= margin < 0.5
        or boxes.ndim != 2
        or len(boxes) < 1
        or boxes.shape[1] != 4
        or not np.isfinite(boxes).all()
        or (boxes[:, 2:] <= boxes[:, :2]).any()
    ):
        raise ValueError("Use positive visible rectangles, frame size and valid margins.")
    lo, hi = boxes[:, :2].min(axis=0), boxes[:, 2:].max(axis=0)
    size = np.array([w, h], dtype=float)
    shift = (size - hi - lo) * 0.5 + np.array((x, y))
    if (lo + shift < size * margin - 1e-6).any() or (hi + shift > size * (1 - margin) + 1e-6).any():
        raise ValueError("The mark would cross the specified safe area.")
    return tuple(map(float, shift))


def ridge(field, progress, *, softness=1.0, band=0.0):
    """Coverage and a temporary leading band for a reveal tied to the actual subject.

    field holds a finite *arrival order*, such as measured distance along an
    engraved surface or the output of a simulation. softness and band use those
    same units. At progress 0 and 1 the band is exactly empty. No wraparound.
    """
    a = np.asarray(field, np.float32)
    _finite(progress, softness, band)
    if a.ndim != 2 or not a.size or not np.isfinite(a).all() or softness <= 0 or band < 0:
        raise ValueError("Use a finite 2D field, positive softness and nonnegative band.")
    if progress <= 0:
        return np.zeros_like(a), np.zeros_like(a)
    if progress >= 1:
        return np.ones_like(a), np.zeros_like(a)
    first, last = float(a.min()), float(a.max())
    level = (first - softness) + (last - first + 2 * softness + band) * progress
    u = np.clip((level - a) / softness + 0.5, 0, 1)
    fill = u * u * (3 - 2 * u)
    if band == 0:
        return fill, np.zeros_like(fill)
    v = np.clip((level - band - a) / softness + 0.5, 0, 1)
    return fill, np.maximum(0, fill - v * v * (3 - 2 * v))
