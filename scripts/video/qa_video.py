"""QA for the assembled final video; writes WORK_DIR/qa.json and a contact sheet.

uv run python scripts/video/qa_video.py WORK_DIR
"""

import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1]).resolve()
MP4 = W / "reproscout-final-v4.mp4"
SRT = W / "reproscout-final-v4.srt"
TARGET, TOL = 220.0, 10.0


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


probe = json.loads(
    run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(MP4)).stdout
)
v = next(s for s in probe["streams"] if s["codec_type"] == "video")
a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
num, den = map(int, v["r_frame_rate"].split("/"))
decode = run("ffmpeg", "-v", "error", "-i", str(MP4), "-f", "null", "-")
ebu = run(
    "ffmpeg",
    "-hide_banner",
    "-nostats",
    "-i",
    str(MP4),
    "-filter_complex",
    "ebur128=peak=true",
    "-f",
    "null",
    "-",
).stderr
lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ebu)[-1])
peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", ebu)[-1])


def secs(x):
    h, m, s = x.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


subs = []
for block in SRT.read_text().strip().split("\n\n"):
    lines = block.splitlines()
    st, en = lines[1].split(" --> ")
    subs.append({"start": secs(st), "end": secs(en), "lines": lines[2:]})
overlaps = [(i + 1, i + 2) for i, (x, y) in enumerate(zip(subs, subs[1:])) if y["start"] < x["end"]]
too_many_lines = [i + 1 for i, s in enumerate(subs) if len(s["lines"]) > 2]
zero_len = [i + 1 for i, s in enumerate(subs) if s["end"] <= s["start"]]

tl = json.loads((W / "timeline.json").read_text())
seen = {tuple(x) for x in tl["seen"]}
need = [("slide", n) for n in range(1, 11)] + [
    ("clip", c)
    for c in ("completed-app", "completed-offline", "blocked-app", "blocked-offline", "study")
]
missing = [list(x) for x in need if x not in seen]
vdur, adur = float(v["duration"]), float(a["duration"])
total = float(probe["format"]["duration"])

sections = [
    {
        "id": s["id"],
        "slide": s["slide"],
        "span_s": round(s["span"][1] - s["span"][0], 2),
        "narration_s": round(s["audio_end"] - s["audio_start"], 2),
    }
    for s in tl["sections"]
]
screen_time = {}
for x in tl["visual"]:
    key = f"slide-{x['what']:02d}" if x["kind"] == "slide" else x["what"]
    screen_time[key] = round(screen_time.get(key, 0) + x["end"] - x["start"], 2)

checks = {
    "full_decode": {
        "ok": decode.returncode == 0 and not decode.stderr.strip(),
        "errors": decode.stderr.strip()[:500],
    },
    "resolution": {
        "ok": (v["width"], v["height"]) == (1920, 1080),
        "value": f"{v['width']}x{v['height']}",
    },
    "fps": {"ok": abs(num / den - 30) < 1e-6, "value": v["r_frame_rate"]},
    "codecs": {
        "ok": v["codec_name"] == "h264" and a["codec_name"] == "aac",
        "video": v["codec_name"],
        "audio": a["codec_name"],
        "pix_fmt": v.get("pix_fmt"),
    },
    "av_end_within_0.2s": {
        "ok": abs(vdur - adur) <= 0.2,
        "video_s": vdur,
        "audio_s": adur,
        "diff_s": round(abs(vdur - adur), 3),
    },
    "loudness": {
        "ok": abs(lufs + 16) <= 1.0,
        "integrated_lufs": lufs,
        "true_peak_dbfs": peak,
        "target": -16,
    },
    "subtitles": {
        "ok": not overlaps and not too_many_lines and not zero_len,
        "count": len(subs),
        "overlaps": overlaps,
        "more_than_2_lines": too_many_lines,
        "zero_length": zero_len,
        "burned_in": True,
        "srt": SRT.name,
    },
    "every_slide_and_capture_appears": {
        "ok": not missing,
        "missing": missing,
        "screen_time_s": screen_time,
    },
    "duration": {
        "ok": abs(total - TARGET) <= TOL,
        "total_s": round(total, 2),
        "target_s": TARGET,
        "tolerance_s": TOL,
        "mm_ss": f"{int(total // 60)}:{total % 60:04.1f}",
    },
}
qa = {
    "file": MP4.name,
    "bytes": MP4.stat().st_size,
    "all_ok": all(c["ok"] for c in checks.values()),
    "checks": checks,
    "sections": sections,
}
(W / "qa.json").write_text(json.dumps(qa, indent=2) + "\n")

# contact sheet: one frame every 8 s, 6 columns
run(
    "ffmpeg",
    "-y",
    "-v",
    "error",
    "-i",
    str(MP4),
    "-vf",
    "fps=1/8,scale=320:-1,tile=6x5:padding=4:color=black",
    "-frames:v",
    "1",
    "-q:v",
    "3",
    str(W / "reproscout-final-v4-contact-sheet.jpg"),
)
print(json.dumps({k: c["ok"] for k, c in checks.items()}), "all_ok", qa["all_ok"])
