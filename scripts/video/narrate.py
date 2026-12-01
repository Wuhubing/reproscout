"""Synthesize the narration with the author's enrolled cloned voice and check it with ASR.

The author authorized Qwen TTS with their own enrolled voice. The key is read only from the
QWEN_API_KEY environment variable and is never printed or written. Per section:

1. TTS (DashScope SpeechSynthesizer, model and voice id from the voice record, wav 24 kHz);
2. ASR (qwen-audio-3.1-asr-flash) of the synthesized wav;
3. word error rate of the ASR transcript against the spoken TTS text, after normalization.

A section whose transcript differs is regenerated, at most --max-regen times; every attempt
and its word error is kept in OUT/narration-qa.json, with the request count.

    QWEN_API_KEY=... uv run python scripts/video/narrate.py \
        deliverables/final-video/narration-tts.json VOICE_RECORD.json OUT_DIR [--only 03-tech]
"""

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://ws-6pudv9l5cc4kyk5j.ap-southeast-1.maas.aliyuncs.com/api/v1"
ASR_MODEL = "qwen-audio-3.1-asr-flash"

# Equivalent spellings between the spoken TTS text and what ASR may write.
EQUIV = [
    (r"\brepro[\s-]*scout\b", "reproscout"),
    (r"\ba\.?\s?i\.?(?=\W|$)", "ai"),
    (r"\bg\.?\s?p\.?\s?t\.?(?=\W|$)", "gpt"),
    (r"\bm\.?\s?i\.?\s?t\.?(?=\W|$)", "mit"),
    (r"\bgpt[\s-]*5\.4\b", "gpt five point four"),
    (r"\b2548\.07\b", "twenty five forty eight point zero seven"),
    (r"\b2,548\.07\b", "twenty five forty eight point zero seven"),
    (r"\b0\.83\b", "zero point eight three"),
    (r"\b4,?448\b", "four thousand four hundred forty eight"),
    (
        r"\bfour thousand,? four hundred (and )?forty[\s-]*eight\b",
        "four thousand four hundred forty eight",
    ),
    (r"\b368\b", "three hundred sixty eight"),
    (r"\bthree hundred (and )?sixty[\s-]*eight\b", "three hundred sixty eight"),
    (r"\bcore[\s-]*bench\b", "core bench"),
    (r"\bhash[\s-]*checked\b", "hash checked"),
    (r"\b20\b", "twenty"),
    (r"\b41\b", "forty one"),
    (r"\b3\b", "three"),
    (r"\b4\b", "four"),
    (r"\b2\b", "two"),
    (r"\bscikit[\s-]*learn\b", "scikitlearn"),
    (r"\bsci[\s-]*kit[\s-]*learn\b", "scikitlearn"),
    (r"\bre[\s-]*hashes\b", "rehashes"),
    (r"\bend[\s-]*to[\s-]*end\b", "end to end"),
    (r"\bweibing\b", "weibing"),
]


def norm(text):
    t = text.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    for pat, rep in EQUIV:
        t = re.sub(pat, rep, t)
    t = t.replace("-", " ")
    t = re.sub(r"[^a-z0-9' ]+", " ", t)
    return t.split()


def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        d[i][0] = i
    for j in range(len(h) + 1):
        d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(
                d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1])
            )
    # word-level diff for the report
    i, j, diff = len(r), len(h), []
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (r[i - 1] != h[j - 1]):
            if r[i - 1] != h[j - 1]:
                diff.append(f"{r[i - 1]}->{h[j - 1]}")
            i, j = i - 1, j - 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            diff.append(f"-{r[i - 1]}")
            i -= 1
        else:
            diff.append(f"+{h[j - 1]}")
            j -= 1
    return d[len(r)][len(h)], len(r), diff[::-1]


class Api:
    def __init__(self, key):
        self.key = key
        self.requests = {"tts": 0, "asr": 0}

    def post(self, path, body, kind):
        self.requests[kind] += 1
        req = urllib.request.Request(
            BASE + path,
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace").replace(self.key, "[REDACTED]")
            raise SystemExit(f"{kind} HTTP {e.code}: {raw[:600]}")


def synthesize(api, voice, text, dest):
    r = api.post(
        "/services/audio/tts/SpeechSynthesizer",
        {
            "model": voice["model"],
            "input": {
                "text": text,
                "voice": voice["voice_id"],
                "format": "wav",
                "sample_rate": 24000,
            },
        },
        "tts",
    )
    url = r.get("output", {}).get("audio", {}).get("url")
    if not url:
        raise SystemExit("TTS returned no audio: " + json.dumps(r)[:400])
    with urllib.request.urlopen(url, timeout=120) as f:
        raw = f.read()
    tmp = dest.with_suffix(".provider.wav")
    tmp.write_bytes(raw)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(tmp),
            "-ac",
            "1",
            "-ar",
            "24000",
            "-c:a",
            "pcm_s16le",
            str(dest),
        ],
        check=True,
    )
    tmp.unlink()
    return r.get("usage", {})


def transcribe(api, wav):
    body = {
        "model": ASR_MODEL,
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_audio",
                            "input_audio": {
                                "data": "data:audio/wav;base64,"
                                + base64.b64encode(wav.read_bytes()).decode()
                            },
                        }
                    ],
                }
            ]
        },
        "parameters": {"format": "wav", "sample_rate": "24000", "language_hints": ["en"]},
    }
    r = api.post("/services/aigc/multimodal-generation/generation", body, "asr")
    wav.with_suffix(".asr.json").write_text(json.dumps(r, indent=1))
    if "sentence" in r:  # this endpoint returns the recognized sentence with word timings
        sentences = r["sentence"] if isinstance(r["sentence"], list) else [r["sentence"]]
        return " ".join(x.get("text", "").strip() for x in sentences).strip()
    content = r["output"]["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content.strip()


def duration(wav):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return float(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", type=Path)
    ap.add_argument("voice", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--max-regen", type=int, default=2)
    a = ap.parse_args()
    key = os.environ.get("QWEN_API_KEY")
    if not key:
        raise SystemExit("QWEN_API_KEY is not set")
    rec = json.loads(a.voice.read_text())
    voice = {"model": rec["model"], "voice_id": rec["voice_id"]}
    sections = json.loads(a.script.read_text())["sections"]
    a.out.mkdir(parents=True, exist_ok=True)
    qa_path = a.out / "narration-qa.json"
    qa = (
        json.loads(qa_path.read_text())
        if qa_path.exists()
        else {
            "model": voice["model"],
            "asr_model": ASR_MODEL,
            "sections": {},
            "requests": {"tts": 0, "asr": 0},
            "requests_note": "counts made by this script",
        }
    )
    api = Api(key)
    for s in sections:
        if a.only and s["id"] not in a.only:
            continue
        entry = qa["sections"].setdefault(s["id"], {"attempts": []})
        for attempt in range(len(entry["attempts"]), a.max_regen + 1):
            wav = a.out / f"{s['id']}-a{attempt}.wav"
            if wav.exists():  # synthesized earlier but not yet checked: reuse, no new request
                usage = {"reused": True}
            else:
                usage = synthesize(api, voice, s["tts"], wav)
            transcript = transcribe(api, wav)
            errors, n, diff = wer(s["tts"], transcript)
            entry["attempts"].append(
                {
                    "file": wav.name,
                    "seconds": round(duration(wav), 2),
                    "transcript": transcript,
                    "word_errors": errors,
                    "words": n,
                    "wer": round(errors / n, 4),
                    "diff": diff,
                    "usage": usage,
                }
            )
            print(s["id"], f"attempt {attempt}", f"errors {errors}/{n}", diff, flush=True)
            qa_path.write_text(json.dumps(qa, indent=2) + "\n")
            if errors == 0:
                break
        best = min(entry["attempts"], key=lambda x: (x["word_errors"], -entry["attempts"].index(x)))
        entry["chosen"] = best["file"]
        qa["requests"] = {k: qa["requests"].get(k, 0) + api.requests[k] for k in api.requests}
        api.requests = {"tts": 0, "asr": 0}
        qa_path.write_text(json.dumps(qa, indent=2) + "\n")
    print("requests", qa["requests"], flush=True)


if __name__ == "__main__":
    sys.exit(main())
