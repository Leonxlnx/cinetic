"""Find useful timing landmarks in a recording. Requires NumPy and FFmpeg.
The grid estimates pulse, not the first beat of a bar. Listen and confirm the phrase.
"""

import argparse
import csv
import html
import math
import os
import subprocess as sp
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np


def decode(src, start=0, seconds=None, rate=16000):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "2",
        "-ss",
        str(start),
        "-i",
        str(Path(src).resolve()),
    ]
    if seconds is not None:
        cmd += ["-t", str(seconds)]
    # Preserve mono level. Use the louder decoded channel for stereo, avoiding phase cancellation.
    n = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=channels",
            "-of",
            "csv=p=0",
            str(Path(src).resolve()),
        ]
    ).strip()
    if not n:
        raise ValueError("No audio stream.")
    channels = 1 if n == b"1" else 2
    raw = sp.check_output(
        cmd + ["-vn", "-map", "0:a:0", "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"]
    )
    stereo = np.frombuffer(raw, "<f4").reshape(-1, channels)
    if not len(stereo):
        raise ValueError("No samples in excerpt.")
    x = stereo[:, int(np.argmax(np.sum(stereo * stereo, axis=0)))].copy()
    if not len(x) or np.max(np.abs(x)) < 1e-6 or not np.isfinite(x).all():
        raise ValueError("Empty, silent or invalid excerpt.")
    return x


def take(x):
    """Report separate transient candidates for a click train, landing or longer effect."""
    # 1 ms buckets. A rise and its peak are separate marks for soft vs. percussive sounds.
    p = np.pad(x, (0, (-len(x)) % 48)).reshape(-1, 48)
    rms = np.sqrt((p * p).mean(1))
    sm = np.convolve(np.pad(rms, (2, 2)), np.ones(5) / 5, "valid")
    prev = np.convolve(np.pad(sm, (24, 0)), np.ones(20) / 20, "valid")[: len(sm)]
    attack = np.maximum(sm - prev, 0)
    peaks = []
    for i in np.argsort(-attack):
        if attack[i] < 0.08 * attack.max() or len(peaks) >= 10:
            break
        if any(abs(i - k) < 65 for k in peaks):
            continue
        peaks.append(int(i))
    result = []
    for i in sorted(peaks):
        stop = min(len(x), (i + 49) * 48)
        start = max(0, (i - 5) * 48)
        body = start + np.argmax(np.abs(x[start:stop]))
        # Walk back from the rise to the nearest quiet window.
        j = int(np.argmax(rms[i : i + 10])) + i
        gate = 0.095 * rms[j]
        while j > max(0, i - 26) and rms[j - 1] >= gate:
            j -= 1
        onset = j * 48 + int(np.argmax(np.abs(p[j]) >= gate))
        result.append(
            (
                round(onset / 48, 2),
                round(float(body) / 48, 2),
                round(20 * math.log10(max(1e-9, abs(float(x[body])))), 1),
            )
        )
    return result


HZ = 250


def features(x):
    """4 ms spectral flux at three scales. Process blocks so long songs fit on small machines."""
    if len(x) < 16000 * 3:
        raise ValueError("Use --fx for a one-shot or select at least three seconds of music.")
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (256, 256)), 512)[::64]
    win = np.hanning(512).astype("f")
    out = []
    prev = np.zeros((2, 257), np.float32)
    for i in range(0, len(frames), 1024):
        seg = frames[i : i + 1024]
        mag = np.abs(np.fft.rfft(seg * win, axis=1))
        log = np.log1p(2 * mag)
        flux = np.maximum(log - np.concatenate([prev, log])[:-2], 0)
        prev = log[-2:]
        out.append(
            np.stack(
                [
                    flux[:, 1:6].sum(1),
                    flux[:, 6:54].sum(1),
                    flux[:, 54:].sum(1),
                    np.sum(mag[:, 1:6] ** 2, 1),
                    np.mean(seg**2, 1),
                ]
            )
        )
    low, mid, high, kick, power = np.concatenate(out, axis=1)

    def norm(a):
        return np.minimum(2, a / max(1e-10, np.percentile(a, 98.5)))

    # The window difference precedes the centroid of the audible attack by about one hop.
    onset = 0.44 * norm(low) + 0.36 * norm(mid) + 0.20 * norm(high)
    return np.r_[0.0, onset[:-1]], kick, power


def tempo(flux):
    """Search common subdivisions. Return several candidates to make half-time ambiguity visible."""
    x = flux - np.mean(flux)
    n = 2 ** (len(x) * 2 - 1).bit_length()
    r = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: len(x)]
    bpms = np.arange(65.0, 186.0, 0.05)
    # Reward a pulse that fits the recording for several consecutive bars.
    score = np.zeros(len(bpms))
    for k in range(1, 17):
        lag = k * (60 * HZ) / bpms
        weight = (1.5 if k in (1, 2, 4, 8) else 0.75) / (1 + 0.055 * k)
        score += weight * np.interp(lag, np.arange(len(r)), r, right=0)
    choices = []
    for i in np.argsort(-score):
        b = round(float(bpms[i]), 2)
        if all(abs(b - v) > 2 for v in choices):
            choices.append(b)
        if len(choices) == 3:
            break
    return choices


def pulse(flux, bpm, details=False):
    # Circular histogram, smoothed on the time scale of a kick. Offsets wrap at beat boundaries.
    period = 60 / bpm
    phase = np.rint((np.arange(len(flux)) / (HZ * period)) * 1024).astype("int64") % 1024
    hist = np.bincount(phase, weights=flux, minlength=1024)
    dist = np.minimum(np.arange(1024), 1024 - np.arange(1024)) * period / 1024
    smooth = np.fft.irfft(np.fft.rfft(hist) * np.fft.rfft(np.exp(-0.5 * (dist / 0.011) ** 2)))
    i = int(smooth.argmax())
    rotated = np.take(smooth, (np.arange(1024) + i) % 1024)
    j = int(np.where(dist > 0.08, rotated, -np.inf).argmax())
    score = round(float(rotated[j] / max(smooth[i], 1e-12)), 3)
    result = (period * i / 1024, score)
    return result + (period * ((i + j) % 1024) / 1024,) if details else result


def analyze(src, start=0, seconds=None, bpm=None, zero=None, fps=60):
    x = decode(src, start, seconds)
    flux, bass, energy = features(x)
    guesses = tempo(flux)
    b = bpm or guesses[0]
    phase, second, rival = pulse(flux, b, details=True)
    step = 60 / b
    strong_energy = np.max(energy)
    # First clear signal is a timing clue, never an automatic downbeat override.
    first_signal = start + np.argmax(energy > strong_energy * 1e-3) / HZ
    if zero is None:
        zero = start + phase
        if phase > step - 0.018:
            zero = start
    dur = len(x) / 16000
    first = math.ceil((start - zero) / step - 1e-8)
    strong = np.percentile(flux, 95)

    def at(t):
        return max(0, min(len(flux), round(t * HZ)))

    def dB(x):
        return round(float(10 * np.log10(max(1e-12, x))), 1)

    rows = []
    for k in range(first, math.ceil((start + dur - zero) / step)):
        t = zero + k * step - start
        if t >= dur or round(t * fps) >= round(dur * fps):
            continue
        a, c = at(t - 0.055), at(t + 0.055)
        peak = a + np.argmax(flux[a:c])
        a, c = at(t), at(t + step)
        if a >= c:
            continue
        rows.append(
            {
                "beat": k,
                "source_s": round(start + t, 6),
                "edit_s": round(t, 6),
                "frame": round(t * fps),
                "rise_ms": round((peak / HZ - t) * 1000),
                "attack": round(float(flux[peak] / max(1e-9, strong)), 2),
                "rms_db": dB(np.mean(energy[a:c])),
                "bass_db_rel": dB(np.mean(bass[a:c]) / max(1e-9, np.mean(bass))),
            }
        )
    if not rows:
        raise ValueError("The excerpt has no complete pulse at this frame rate.")
    return {
        "bpm": b,
        "guesses": guesses,
        "zero": zero,
        "second": second,
        "measured": start + phase,
        "rival": start + rival,
        "activity": float(first_signal),
        "duration": dur,
        "rows": rows,
    }


def chart(report, dest, label):
    rows = report["rows"]
    count = 32
    height = 112 + math.ceil(len(rows) / count) * 155
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="{height}" viewBox="0 0 1180 {height}">',
        "<style>text{font:13px system-ui,sans-serif;fill:#242321} .num{font:12px monospace} .head{font-size:21px;font-weight:600}</style>",
        '<rect width="100%" height="100%" fill="#f8f6f1"/>',
        f'<text class="head" x="30" y="36">{html.escape(label[:54])}  /  {report["bpm"]:g} BPM</text>',
        '<text x="30" y="65">Each column is one pulse. Blue shows level, orange shows low end relative to the song, black dots mark nearby attacks. Confirm bar one by ear.</text>',
    ]
    for i, r in enumerate(rows):
        col = i % count
        x = 126 + col * 32
        y = 105 + i // count * 155
        if col == 0:
            parts.extend(
                [
                    f'<text class="num" x="28" y="{y + 44}">{r["edit_s"]:.2f} s</text>',
                    f'<text class="num" x="28" y="{y + 64}">f{r["frame"]}</text>',
                ]
            )
        parts.append(
            f'<rect x="{x}" y="{y}" width="32" height="106" fill="{"#e6e5e2" if col // 4 % 2 == 0 else "#efede9"}"/>'
        )
        if col % 4 == 0:
            parts.append(f'<text class="num" x="{x + 2}" y="{y - 6}">{r["beat"]}</text>')
        amp = max(0, min(74, (r["rms_db"] + 40) * 2))
        low = max(0, min(20, (r["bass_db_rel"] + 9) * 1.25))
        dx = max(1, min(31, 16 + r["rise_ms"] * 0.27))
        parts.extend(
            [
                f'<rect x="{x + 4}" y="{y + 78 - amp}" width="24" height="{amp}" fill="#2157ce"/>',
                f'<rect x="{x + 4}" y="{y + 102 - low}" width="24" height="{low}" fill="#de562b"/>',
                f'<circle cx="{x + dx:.1f}" cy="{y + 73 - amp}" r="{min(4, 2.4 * r["attack"]):.1f}" fill="#1e1b19"/>',
            ]
        )
    dest.write_text("\n".join(parts + ["</svg>"]), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--start", type=float, default=0, help="Source in-point in seconds.")
    parser.add_argument("--seconds", type=float, help="Excerpt length. Default to the end.")
    parser.add_argument("--fps", type=float, default=60)
    parser.add_argument(
        "--fx", action="store_true", help="Measure a take instead of fitting a music grid."
    )
    parser.add_argument("--frame", type=int, help="Place a recorded action here with --fx.")
    parser.add_argument("--bpm", type=float, help="Prefer a known tempo for a steady recording.")
    parser.add_argument("--zero", type=float, help="Mark a confirmed beat zero, in source seconds.")
    parser.add_argument("--out", type=Path, help="Write timing.csv and map.svg in this directory.")
    a = parser.parse_args()
    if any(
        v is not None and not math.isfinite(v) for v in (a.start, a.seconds, a.bpm, a.fps, a.zero)
    ):
        parser.error("Time and tempo must be finite.")
    if a.start < 0 or a.fps <= 0 or (a.seconds is not None and a.seconds <= 0):
        parser.error("Invalid trim or frame rate.")
    if a.fx:
        x = decode(a.file, a.start, a.seconds, 48000)
        hits = take(x)
        print("Candidate source onsets and body peaks. Choose the sound that matches the picture.")
        for attack, peak, db in hits:
            print(
                f"attack {a.start * 1000 + attack:9.2f} ms  peak {a.start * 1000 + peak:9.2f} ms   {db:6.1f} dBFS",
                end="",
            )
            if a.frame is not None:
                print(f"  put trimmed take at {a.frame / a.fps - attack / 1000:.5f} s", end="")
            print()
        return
    if a.bpm is not None and not 30 <= a.bpm <= 300:
        parser.error("Use BPM in 30..300.")
    m = analyze(a.file, a.start, a.seconds, a.bpm, a.zero, a.fps)
    print(
        f"Candidate tempos {m['guesses']}. Using {m['bpm']} BPM and beat zero at {m['zero']:.4f} s in source."
    )
    print(
        f"Measured phase {m['measured']:.4f} s, alternative {m['rival']:.4f} s at {100 * m['second']:.0f}% strength."
    )
    print(
        f"First clear activity near {m['activity']:.3f} s in source. Confirm the downbeat by ear and use --zero to set it."
    )
    if a.out:
        a.out.mkdir(exist_ok=True, parents=True)
        with (a.out / "timing.csv").open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=m["rows"][0].keys())
            w.writeheader()
            w.writerows(m["rows"])
        chart(m, a.out / "map.svg", a.file.name)
        print(a.out / "timing.csv", a.out / "map.svg")
    else:
        for r in m["rows"][::4]:
            print(
                f"{r['beat']:4d}   {r['edit_s']:7.3f}s   f{r['frame']:<6d}   {r['rms_db']:6.1f} dBFS   bass {r['bass_db_rel']:+5.1f} dB"
            )


if __name__ == "__main__":
    main()
