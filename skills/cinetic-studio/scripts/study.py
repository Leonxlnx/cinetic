"""Study local motion, repeated scale changes and the closing image of a film.

Use FFmpeg, ffprobe and NumPy. Optical tracking is optional and uses OpenCV.
Results point to frames to inspect. They do not measure artistic quality.
"""

import argparse
import itertools
import json
import math
import subprocess as sp
from pathlib import Path

import numpy as np


def metadata(path):
    raw = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time,duration_time:stream=width,height:stream_side_data=rotation",
            "-of",
            "json",
            str(path),
        ]
    )
    m = json.loads(raw)
    if not m.get("streams") or not m.get("packets"):
        raise ValueError("Provide a local movie with a readable picture track.")
    st = m["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    if any(int(r.get("rotation", 0)) % 180 for r in st.get("side_data_list", [])):
        w, h = h, w
    packets = m["packets"]
    if not all("pts_time" in p for p in packets):
        raise ValueError("This video needs presentation timestamps on each picture.")
    times = np.sort([float(p["pts_time"]) for p in packets])
    if len(times) < 2 or np.any(np.diff(times) <= 0):
        raise ValueError("Need distinct ordered timestamps for at least two frames.")
    last = max(packets, key=lambda p: float(p["pts_time"]))
    tail = float(last.get("duration_time") or 0) or float(np.median(np.diff(times)))
    return (w, h), times - times[0], float(times[-1] - times[0] + tail)


def read(path, size):
    """Stream in presentation order. Never store the full frame sequence."""
    w, h = size
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        f"scale={w}:{h}:flags=area,format=bgr24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        try:
            while True:
                buf = p.stdout.read(w * h * 3)
                if not buf:
                    break
                if len(buf) != w * h * 3:
                    raise ValueError("Unexpected partial decoded frame.")
                yield np.frombuffer(buf, np.uint8).reshape((h, w, 3))
            if p.wait():
                raise RuntimeError("FFmpeg could not decode the full video.")
        finally:
            if p.poll() is None:
                p.kill()


def fit(cv, one, two):
    """Require tracked points spread over a substantial area in both dimensions."""
    a = cv.cvtColor(one, cv.COLOR_BGR2GRAY)
    b = cv.cvtColor(two, cv.COLOR_BGR2GRAY)
    h, w = a.shape
    x = cv.goodFeaturesToTrack(a, 160, 0.015, 8)
    if x is None or len(x) < 12:
        return None
    y, ok, error = cv.calcOpticalFlowPyrLK(
        a, b, x, None, winSize=(19, 19), maxLevel=2, criteria=(3, 14, 0.01)
    )
    valid = (ok[:, 0] > 0) & (error[:, 0] < 24)
    if valid.sum() < 10:
        return None
    corners = x[valid, 0]
    m, mask = cv.estimateAffinePartial2D(
        corners,
        y[valid, 0],
        method=cv.RANSAC,
        ransacReprojThreshold=2,
        maxIters=140,
        confidence=0.986,
        refineIters=7,
    )
    if m is None:
        return None
    kept = corners[mask[:, 0] > 0]
    if len(kept) < 0.47 * len(x):
        return None
    if (
        cv.contourArea(cv.convexHull(kept)) <= 0.13 * w * h
        or min(np.ptp(kept, axis=0) / (w, h)) <= 0.36
    ):
        return None
    ratio = math.hypot(*m[0, :2])
    if ratio <= 0:
        return None
    return round(ratio, 5)


def runs(samples):
    """A same-direction change over three or more tenths, excluding tiny drift."""
    result = []
    prev = start = 0
    for j in range(len(samples) + 1):
        s = samples[j]["ratio"] if j < len(samples) else None
        sign = 0 if s is None or abs(s - 1) <= 0.014 else (1 if s > 1 else -1)
        if sign != prev:
            if prev and j - start >= 3:
                factor = math.prod(x["ratio"] for x in samples[start:j])
                if abs(math.log(factor)) >= 0.073:
                    result.append(
                        {
                            "first": samples[start]["previous"],
                            "last": samples[j - 1]["frame"],
                            "ratio": round(factor, 3),
                        }
                    )
            prev, start = sign, j
    return result


def signature(image):
    """A rough union box for an isolated mark on a flat field, in preview pixels."""
    h, w = image.shape[:2]
    frame = image.astype(np.int16)
    band = max(1, round(min(h, w) * 0.04))
    rim = np.concatenate(
        [a.reshape(-1, 3) for a in (frame[:band], frame[-band:], frame[:, :band], frame[:, -band:])]
    )
    ground = np.median(rim, axis=0)
    if np.percentile(np.max(np.abs(rim - ground), axis=1), 95) > 14:
        return {"status": "complex background"}
    yy, xx = np.nonzero(np.max(np.abs(frame - ground), axis=2) > 28)
    if len(xx) < 8:
        return {"status": "no clear mark"}
    l, t, r, b = int(xx.min()), int(yy.min()), int(xx.max() + 1), int(yy.max() + 1)
    if min(l, t, w - r, h - b) < band:
        return {"status": "foreground touches outer margin"}
    return {
        "status": "inspect visible bounds",
        "box": [l, t, r, b],
        "coverage": round(len(xx) / (w * h), 5),
        "offset_percent": [round(50 * (l + r - w) / w, 2), round(50 * (t + b - h) / h, 2)],
    }


def compare(a, b):
    return float((np.max(np.abs(a.astype(np.int16) - b), axis=2) >= 22).mean())


def _nearest(times, t):
    j = int(np.searchsorted(times, t))
    if j == 0 or j == len(times):
        return min(j, len(times) - 1)
    return j - 1 if t - times[j - 1] <= times[j] - t else j


def study(path, tracking="auto"):
    path = Path(path).resolve(strict=True)
    (w, h), times, duration = metadata(path)
    cv = None
    if tracking != "off":
        try:
            import cv2 as cv

            cv.setNumThreads(1)
        except ImportError as err:
            if tracking == "on":
                raise RuntimeError(
                    "Install opencv-python-headless in the project for tracking."
                ) from err
    fac = 352 / max(w, h)
    size = tuple(max(2, round(v * fac)) for v in (w, h))
    wanted = {_nearest(times, t) for t in np.arange(0.1, duration - 0.01, 0.1)}
    samples = []
    last = first = None
    prev = 0
    changed = 0
    i = -1
    for i, pic in enumerate(read(path, size)):
        if i >= len(times):
            raise ValueError("More decoded pictures than presentation timestamps.")
        if last is None:
            first = pic
        elif compare(last, pic) > 0.001:
            changed = i
        last = pic
        if i and i in wanted:
            samples.append(
                {
                    "previous": prev,
                    "frame": i,
                    "time": round(float(times[i]), 6),
                    "area": round(compare(first, pic), 5),
                    "ratio": fit(cv, first, pic) if cv else None,
                }
            )
            first, prev = pic, i
    if i + 1 != len(times) or last is None:
        raise ValueError("Packet and picture counts differ. Inspect the source stream.")
    shared = runs(samples)
    turns = []
    for a, b in itertools.pairwise(shared):
        if times[b["first"]] - times[a["last"]] <= 1.5 and (a["ratio"] < 1) != (b["ratio"] < 1):
            turns.append([a["last"], b["first"]])
    shortlist = []
    for s in sorted(samples, key=lambda item: -item["area"]):
        j = s["frame"]
        if s["area"] < 0.015 or any(abs(times[j] - times[f]) < 0.6 for f in shortlist):
            continue
        shortlist.append(j)
        if len(shortlist) == 8:
            break
    travel = sum(float(times[m["last"]] - times[m["first"]]) for m in shared)
    return {
        "file": path.name,
        "frames": len(times),
        "seconds": round(duration, 6),
        "preview": size,
        "tracking": bool(cv),
        "tracked_fraction": round(sum(s["ratio"] is not None for s in samples) / len(samples), 4)
        if cv and samples
        else None,
        "scale_seconds": round(travel, 3) if cv else None,
        "scale_runs": shared if cv else None,
        "nearby_reversals": turns if cv else None,
        "changes": sorted(shortlist),
        "median_changed_fraction": round(float(np.median([s["area"] for s in samples])), 4)
        if samples
        else None,
        "last_detected_change": changed,
        "quiet_tail_seconds": round(duration - float(times[changed]), 3),
        "final_image": signature(last),
        "samples": samples,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movies", type=Path, nargs="+")
    parser.add_argument("--tracking", choices=("auto", "on", "off"), default="auto")
    parser.add_argument("--out", type=Path, help="New JSON file with all measured samples.")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("Choose an unused path for --out.")
    records = []
    for path in args.movies:
        record = study(path, args.tracking)
        records.append(record)
        print(record["file"], record["frames"], "frames,", record["seconds"], "seconds")
        print("Inspect nearby frames", record["changes"])
        if record["tracking"]:
            print("Broad scale changes", record["scale_runs"])
            print("Check direction changes", record["nearby_reversals"])
            print("Share of intervals tracked", record["tracked_fraction"])
        else:
            print("Tracking unavailable or disabled. Check camera moves manually.")
        print("Final image", record["final_image"], "in", record["preview"])
        print("Approximate quiet ending", record["quiet_tail_seconds"], "seconds")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(records, f, indent=2, allow_nan=False)
            f.write("\n")


if __name__ == "__main__":
    main()
