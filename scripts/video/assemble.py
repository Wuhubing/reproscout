"""Assemble the final video: slides + genuine screen captures + cloned-voice narration.

Layout: every frame is a 1920x1080 "stage" (dark background); the slide or capture is scaled to
1648x927 at the top and the subtitles sit in the band below it, so captions never cover slide
text or captured UI. (The local ffmpeg has no libass/freetype, so captions are drawn with PIL.)

Timing comes from the narration itself: ASR word timestamps of each section's audio, mapped
through the pause-tightening map, place every caption and every demo cue (for example the
citation click lands on "cites line three").

    uv run --with numpy --with soundfile --with pillow python scripts/video/assemble.py WORK_DIR

WORK_DIR (private/final-video-v2) must hold slides/slide-NN.png, captures/<clip>/,
narration/narration-qa.json, narration/<attempt>.asr.json and narration/tight/<id>.wav/.map.json.
Writes WORK_DIR/reproscout-final-v4.mp4, .srt, timeline.json and frames/.
"""

import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from narrate import norm  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
W = Path(sys.argv[1]).resolve()
FPS = 30
STAGE_BG = (15, 23, 32)
CONTENT = (1648, 927)
CONTENT_XY = (136, 10)
BAND_TOP = CONTENT_XY[1] + CONTENT[1]
FONT = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
MAX_TEXT_W = 1680
LEAD, GAP, TAIL = 0.6, 0.45, 1.2
TEMPO = 1.08  # whole narration 8% faster, pitch preserved (ffmpeg atempo), approved for the v4 cut
EXTRA_GAP = {"07-demo1": 1.3}  # time for the offline report after "opens offline"

script = json.loads((REPO / "deliverables/final-video/narration-tts.json").read_text())["sections"]
qa = json.loads((W / "narration/narration-qa.json").read_text())


# ------------------------------------------------------------------ audio timeline
def mapper(segs):
    def f(t):
        for i, (a, b, o) in enumerate(segs):
            if t < a:
                return o  # inside a removed pause: snap to the next kept audio
            if t <= b:
                return o + (t - a)
        a, b, o = segs[-1]
        return o + (b - a)

    return f


sections, audio, t = [], [], LEAD
sr = 24000
audio.append(np.zeros(int(LEAD * sr), dtype=np.float32))
for s in script:
    sid = s["id"]
    src = W / f"narration/tight/{sid}.wav"
    if TEMPO != 1:
        fast = W / f"narration/tempo/{sid}.wav"
        fast.parent.mkdir(exist_ok=True)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(src),
                "-af",
                f"atempo={TEMPO}",
                "-ar",
                "24000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(fast),
            ],
            check=True,
        )
        src = fast
    wav, sr = sf.read(src, dtype="float32")
    dur = len(wav) / sr
    chosen = qa["sections"][sid]["chosen"]
    asr = json.loads((W / "narration" / chosen.replace(".wav", ".asr.json")).read_text())
    sent = asr["sentence"] if isinstance(asr["sentence"], list) else [asr["sentence"]]
    f0 = mapper(json.loads((W / f"narration/tight/{sid}.map.json").read_text()))
    f = (lambda g: lambda x: g(x) / TEMPO)(f0)
    # merge sub-word pieces into words (a " " piece separates words)
    words, cur = [], None
    for piece in [w for x in sent for w in x["words"]]:
        txt = piece["text"]
        if txt.strip() == "" or txt.startswith(" "):
            if cur:
                words.append(cur)
            cur = None
        if txt.strip():
            if cur is None:
                cur = {
                    "text": txt.strip(),
                    "b": piece["begin_time"] / 1000,
                    "e": piece["end_time"] / 1000,
                }
            else:
                cur["text"] += txt.strip()
                cur["e"] = piece["end_time"] / 1000
            cur["text"] += piece.get("punctuation", "") or ""
    if cur:
        words.append(cur)
    tokens = []  # (normalized token, global begin, global end)
    for w in words:
        for tok in norm(w["text"]):
            tokens.append((tok, t + f(w["b"]), t + f(w["e"])))
    sections.append(
        {
            "id": sid,
            "slide": s["slide"],
            "start": t,
            "end": t + dur,
            "text": s["text"],
            "tokens": tokens,
        }
    )
    audio.append(wav)
    t += dur
    gap = EXTRA_GAP.get(sid, GAP)
    audio.append(np.zeros(int((gap if s is not script[-1] else TAIL) * sr), dtype=np.float32))
    t += gap if s is not script[-1] else TAIL
TOTAL = round(t * FPS) / FPS
full = np.concatenate(audio)[: int(TOTAL * sr)]
sf.write(W / "narration-full-raw.wav", full, sr, subtype="PCM_16")
S = {s["id"]: s for s in sections}


def cue(sid, phrase, which="b"):
    toks = [x[0] for x in S[sid]["tokens"]]
    want = norm(phrase)
    for i in range(len(toks) - len(want) + 1):
        if toks[i : i + len(want)] == want:
            return (
                S[sid]["tokens"][i][1] if which == "b" else S[sid]["tokens"][i + len(want) - 1][2]
            )
    raise SystemExit(f"cue not found in {sid}: {phrase!r}")


# ------------------------------------------------------------------ captions
def text_w(s):
    return FONT.getlength(s)


def wrap(chunk):
    words, lines, cur = chunk.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial) <= MAX_TEXT_W:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def balanced(chunk):
    """Two roughly equal lines if it fits in two lines, else None."""
    lines = wrap(chunk)
    if len(lines) == 1:
        return lines if text_w(chunk) < 1100 else balance2(chunk)
    if len(lines) == 2:
        return balance2(chunk)
    return None


def balance2(chunk):
    words = chunk.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        if text_w(a) <= MAX_TEXT_W and text_w(b) <= MAX_TEXT_W:
            score = abs(text_w(a) - text_w(b))
            if best is None or score < best[0]:
                best = (score, [a, b])
    return best[1] if best else None


def split_chunks(text):
    # sentence boundaries, never inside a quotation
    parts, last = [], 0
    for m in re.finditer(r'[.!?:;]"?\s+(?=["A-Z0-9])', text):
        cut = m.end()
        if text[:cut].count('"') % 2 == 0:
            parts.append(text[last:cut].strip())
            last = cut
    parts.append(text[last:].strip())
    out = []
    for p in parts:
        stack = [p]
        while stack:
            c = stack.pop(0)
            if len(c) <= 90 and balanced(c):
                out.append(c)
                continue
            # split at the comma/colon closest to the middle
            idx = [m.end() for m in re.finditer(r"[,:;] ", c)]
            if not idx:
                ws = c.split()
                mid = len(ws) // 2
                stack[:0] = [" ".join(ws[:mid]), " ".join(ws[mid:])]
                continue
            k = min(idx, key=lambda i: abs(i - len(c) / 2))
            stack[:0] = [c[:k].strip(), c[k:].strip()]
    return out


captions = []
for s in sections:
    chunks = split_chunks(s["text"])
    ctoks = [norm(c) for c in chunks]
    flat = [x for c in ctoks for x in c]
    atoks = [x[0] for x in s["tokens"]]
    sm = difflib.SequenceMatcher(a=flat, b=atoks, autojunk=False)
    amap = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            amap[blk.a + k] = blk.b + k
    pos = 0
    for c, ct in zip(chunks, ctoks):
        idxs = [amap[i] for i in range(pos, pos + len(ct)) if i in amap]
        pos += len(ct)
        if not idxs:
            raise SystemExit(f"caption not aligned: {c}")
        b, e = s["tokens"][min(idxs)][1], s["tokens"][max(idxs)][2]
        captions.append(
            {"text": c, "lines": balanced(c), "start": b - 0.08, "end": e + 0.3, "section": s["id"]}
        )
for a, b in zip(captions, captions[1:]):
    a["end"] = min(a["end"], b["start"] - 0.04)
for c in captions:
    c["start"], c["end"] = round(max(0, c["start"]), 3), round(c["end"], 3)


# ------------------------------------------------------------------ visuals
def load_clip(name):
    d = W / "captures" / name
    frames = json.loads((d / "frames.json").read_text())
    beats = {b["name"]: b for b in json.loads((d / "beats.json").read_text())["beats"]}
    return {"dir": d, "frames": frames, "times": [f["t"] for f in frames], "beats": beats}


CLIPS = {
    n: load_clip(n)
    for n in ("completed-app", "completed-offline", "blocked-app", "blocked-offline", "study")
}


def clip_frame(name, ct):
    c = CLIPS[name]
    i = max(0, np.searchsorted(c["times"], ct, side="right") - 1)
    return c["dir"] / "frames" / c["frames"][i]["file"]


visual = []  # (out_start, out_end, kind, payload)


def slide(n, a, b):
    visual.append((a, b, "slide", n))


def track(name, a, b, beats):
    """Play beats of a capture between out times a and b.

    beats: list of (beat_name, out_settled or None). Each beat's motion [start, settled] plays at
    real speed and ends at out_settled (None: as soon as possible); the settled frame is held
    until the next beat's motion begins. Holds stretch or shrink; motion is never sped up.
    """
    c = CLIPS[name]
    segs, cur_out, cur_ct = [], a, None
    for bn, out_settled in beats:
        if bn.startswith(
            "@"
        ):  # jump to a clip time with no motion (e.g. a highlight drawn after a beat)
            bt = {"start": float(bn[1:]), "settled": float(bn[1:])}
        else:
            bt = c["beats"][bn]
        d = bt["settled"] - bt["start"]
        if out_settled is None:
            out_settled = cur_out + (0.35 if cur_ct is not None else 0) + d
        start_out = out_settled - d
        if cur_ct is None:  # first beat: open on its settled frame if it has no motion
            start_out = max(a, start_out)
            if start_out > a:
                segs.append((a, start_out, bt["start"], bt["start"]))
        else:
            if start_out < cur_out:  # not enough room: skip the beginning of the motion
                start_out = cur_out
            else:
                segs.append((cur_out, start_out, cur_ct, cur_ct))  # hold
        ct0 = bt["settled"] - (out_settled - start_out)
        segs.append((start_out, out_settled, ct0, bt["settled"]))
        cur_out, cur_ct = out_settled, bt["settled"]
    if cur_out < b:
        segs.append((cur_out, b, cur_ct, cur_ct))
    for s0, s1, c0, c1 in segs:
        s1 = min(s1, b)
        if s1 > s0:
            visual.append((s0, s1, "clip", (name, s0, c0, c1)))
    return segs


sec = {s["id"]: s for s in sections}
bounds = []
for i, s in enumerate(sections):
    prev_end = sections[i - 1]["end"] if i else 0
    bounds.append(0 if i == 0 else (prev_end + s["start"]) / 2)
bounds.append(TOTAL)
B = {s["id"]: (bounds[i], bounds[i + 1]) for i, s in enumerate(sections)}

for sid in (
    "01-intro",
    "02-pitch-v4",
    "03-tech-v4",
    "04-code1",
    "05-code2",
    "06-code3",
    "10-close-v4",
):
    slide(sec[sid]["slide"], *B[sid])

# Demo 1: slide 7, then the completed run in the web app, then its offline report
a, b = B["07-demo1"]
t_app = cue("07-demo1", "asked for") - 0.25
slide(7, a, t_app)
t_off = cue("07-demo1", "and the whole report") - 0.15
track(
    "completed-app",
    t_app,
    t_off,
    [
        ("open", None),
        ("q2", cue("07-demo1", "answers twenty five forty eight") + 0.25),
        ("line3", cue("07-demo1", "one click opens") + 0.7),
        ("source-tab", cue("07-demo1", "the source audit") + 0.2),
        ("source-unchanged", cue("07-demo1", "four input files") + 0.3),
    ],
)
track(
    "completed-offline",
    t_off,
    b,
    [
        ("report-top", None),
        ("scroll-q2", t_off + 1.9),
        ("q2-row", None),
        ("stdout-line3", b - 0.6),
    ],
)

# Demo 2: blocked run in the web app, the cited stderr line in its offline report, slide 8
a, b = B["08-demo2-v4"]
t_err = cue("08-demo2-v4", "points to the exact") - 0.45
t_next = cue("08-demo2-v4", "suggests the next") - 0.05
t_s8 = cue("08-demo2-v4", "to show it works") - 0.25
track(
    "blocked-app",
    a,
    t_err,
    [
        ("open", None),
        ("blocker", cue("08-demo2-v4", "gets stuck") + 0.5),
        ("scroll-inspector", None),
        ("partial-stdout", cue("08-demo2-v4", "scout keeps") + 0.1),
        ("@11.45", None),  # same view with the "not found; downloading" line outlined
    ],
)
track(
    "blocked-offline",
    t_err,
    t_next,
    [
        ("report-top", None),
        ("stderr-line43", cue("08-demo2-v4", "exact error") + 0.2),
    ],
)
track(
    "blocked-app",
    t_next,
    t_s8,
    [("next-action", cue("08-demo2-v4", "suggests the next step", "e") + 0.4)],
)
slide(8, t_s8, b)

# Results: slide 9, the guided review mode under its sentence, slide 9 again
a, b = B["09-results-v4"]
t_study = cue("09-results-v4", "two participants") - 0.25
t_back = cue("09-results-v4", "but one answer") - 0.2
slide(9, a, t_study)
track(
    "study",
    t_study,
    t_back,
    [
        ("start-page", None),
        ("checklist", t_study + 1.9),
        ("case-1", cue("09-results-v4", "the automatic scorer") + 0.1),
        ("status-strip", None),
    ],
)
slide(9, t_back, b)

visual.sort(key=lambda v: v[0])
for v0, v1 in zip(visual, visual[1:]):
    assert abs(v0[1] - v1[0]) < 1e-6 or v0[1] <= v1[0] + 1e-6, (v0, v1)

# ------------------------------------------------------------------ frames
FR = W / "frames"
FR.mkdir(exist_ok=True)
cache = {}


def compose(src, cap_idx):
    key = (str(src), cap_idx)
    if key in cache:
        return cache[key]
    im = Image.new("RGB", (1920, 1080), STAGE_BG)
    content = Image.open(src).convert("RGB")
    if content.size != (1920, 1080):
        content = content.resize((1920, 1080), Image.LANCZOS)
    im.paste(content.resize(CONTENT, Image.LANCZOS), CONTENT_XY)
    if cap_idx is not None:
        d = ImageDraw.Draw(im)
        lines = captions[cap_idx]["lines"]
        lh = 50
        y0 = BAND_TOP + (1080 - BAND_TOP - lh * len(lines)) / 2 - 2
        for k, ln in enumerate(lines):
            d.text((960, y0 + k * lh), ln, font=FONT, fill=(245, 247, 250), anchor="ma")
    path = FR / f"f{len(cache):05d}.jpg"
    im.save(path, quality=93)
    cache[key] = path
    return path


def source_at(tt):
    for v in visual:
        if v[0] - 1e-6 <= tt < v[1]:
            if v[2] == "slide":
                return W / f"slides/slide-{v[3]:02d}.png", ("slide", v[3])
            name, s0, c0, c1 = v[3]
            ct = min(c1, c0 + (tt - s0)) if c1 > c0 else c0
            return clip_frame(name, ct), ("clip", name)
    return W / f"slides/slide-{visual[-1][3]:02d}.png", ("slide", visual[-1][3])


def caption_at(tt):
    for i, c in enumerate(captions):
        if c["start"] <= tt < c["end"]:
            return i
    return None


n_frames = int(round(TOTAL * FPS))
entries, seen = [], set()
for k in range(n_frames):
    tt = k / FPS
    src, tag = source_at(tt)
    seen.add(tag)
    path = compose(src, caption_at(tt))
    if entries and entries[-1][0] == path:
        entries[-1][1] += 1
    else:
        entries.append([path, 1])
with open(W / "frames.ffconcat", "w") as f:
    f.write("ffconcat version 1.0\n")
    for p, n in entries:
        f.write(f"file '{p}'\nduration {n / FPS:.6f}\n")
    f.write(f"file '{entries[-1][0]}'\n")

# ------------------------------------------------------------------ audio loudness + mux
raw = W / "narration-full-raw.wav"
meas = subprocess.run(
    [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(raw),
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ],
    capture_output=True,
    text=True,
).stderr
m = json.loads(meas[meas.rindex("{") : meas.rindex("}") + 1])
ln = (
    f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
    f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
)
out = W / "reproscout-final-v4.mp4"
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(W / "frames.ffconcat"),
        "-i",
        str(raw),
        "-filter_complex",
        f"[0:v]fps={FPS},format=yuv420p[v];[1:a]{ln},aresample=48000[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-tune",
        "stillimage",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        f"{TOTAL:.3f}",
        "-movflags",
        "+faststart",
        str(out),
    ],
    check=True,
)


# ------------------------------------------------------------------ SRT + timeline
def ts(x):
    h, r = divmod(x, 3600)
    mi, s_ = divmod(r, 60)
    return f"{int(h):02d}:{int(mi):02d}:{int(s_):02d},{int(round((s_ % 1) * 1000)) % 1000:03d}"


with open(W / "reproscout-final-v4.srt", "w") as f:
    for i, c in enumerate(captions, 1):
        f.write(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n" + "\n".join(c["lines"]) + "\n\n")

(W / "timeline.json").write_text(
    json.dumps(
        {
            "total": TOTAL,
            "fps": FPS,
            "sections": [
                {
                    "id": s["id"],
                    "slide": s["slide"],
                    "audio_start": round(s["start"], 3),
                    "audio_end": round(s["end"], 3),
                    "span": [round(x, 3) for x in B[s["id"]]],
                }
                for s in sections
            ],
            "visual": [
                {
                    "start": round(v[0], 3),
                    "end": round(v[1], 3),
                    "kind": v[2],
                    "what": v[3] if v[2] == "slide" else v[3][0],
                    "clip_time": None
                    if v[2] == "slide"
                    else [round(v[3][2], 3), round(v[3][3], 3)],
                }
                for v in visual
            ],
            "captions": captions,
            "seen": sorted([list(x) for x in seen]),
            "loudnorm_first_pass": m,
        },
        indent=1,
        default=str,
    )
)
print("total", TOTAL, "frames", n_frames, "unique images", len(cache), "captions", len(captions))
