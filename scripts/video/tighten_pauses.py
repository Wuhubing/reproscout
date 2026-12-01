"""Shorten long pauses in a narration wav without changing the speech itself.

Silences (below -40 dBFS for at least --min seconds) are cut down to --keep seconds, split
evenly around the cut with 10 ms fades; leading and trailing silence is trimmed to --edge.
Speaking rate and pitch are untouched. Prints a JSON line with input/output durations.

    uv run --with numpy --with soundfile python scripts/video/tighten_pauses.py IN.wav OUT.wav
"""

import argparse
import json

import numpy as np
import soundfile as sf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--min", type=float, default=0.45)
    ap.add_argument("--keep", type=float, default=0.40)
    ap.add_argument("--edge", type=float, default=0.08)
    ap.add_argument("--db", type=float, default=-40.0)
    ap.add_argument(
        "--map", help="write kept segments [in_start, in_end, out_start] (seconds) as JSON"
    )
    a = ap.parse_args()
    x, sr = sf.read(a.inp, dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    win = int(0.01 * sr)
    n = len(x) // win
    rms = np.sqrt(np.mean(x[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    silent = 20 * np.log10(rms) < a.db
    # runs of silent windows
    runs, i = [], 0
    while i < n:
        if silent[i]:
            j = i
            while j < n and silent[j]:
                j += 1
            runs.append((i * win, j * win))
            i = j
        else:
            i += 1
    keep_half = int(a.keep * sr / 2)
    edge = int(a.edge * sr)
    fade = int(0.01 * sr)
    pieces, pos, cuts = [], 0, 0
    kept = []  # (in_start, in_end) sample ranges, in order
    for s, e in runs:
        if s == 0:  # leading silence
            pos = max(0, e - edge)
            continue
        if e >= n * win - win:  # trailing silence
            pieces.append(x[pos : s + edge])
            kept.append((pos, s + edge))
            pos = len(x)
            break
        if (e - s) / sr >= a.min:
            seg = x[pos : s + keep_half].copy()
            seg[-fade:] *= np.linspace(1, 0, fade)
            pieces.append(seg)
            kept.append((pos, s + keep_half))
            pos = e - keep_half
            nxt = x[pos : pos + fade].copy()
            x[pos : pos + fade] = nxt * np.linspace(0, 1, fade)
            cuts += 1
    if pos < len(x):
        pieces.append(x[pos:])
        kept.append((pos, len(x)))
    y = np.concatenate(pieces)
    sf.write(a.out, y, sr, subtype="PCM_16")
    if a.map:
        out_pos, segs = 0, []
        for s0, e0 in kept:
            segs.append([round(s0 / sr, 4), round(e0 / sr, 4), round(out_pos / sr, 4)])
            out_pos += e0 - s0
        with open(a.map, "w") as f:
            json.dump(segs, f)
    print(
        json.dumps(
            {
                "in": a.inp,
                "in_s": round(len(x) / sr, 2),
                "out_s": round(len(y) / sr, 2),
                "pauses_shortened": cuts,
            }
        )
    )


if __name__ == "__main__":
    main()
