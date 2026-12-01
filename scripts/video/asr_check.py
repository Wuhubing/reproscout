"""Re-check final (tightened, tempo-adjusted) section audio with Qwen ASR; one ASR request per section.

    QWEN_API_KEY=... uv run python scripts/video/asr_check.py deliverables/final-video/narration-tts.json \
        private/final-video-v2/narration/tempo OUT.json
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from narrate import Api, transcribe, wer  # noqa: E402

script, wav_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
api = Api(os.environ["QWEN_API_KEY"])
res = {
    "note": "ASR of the audio as it is in the video (pauses tightened, atempo from assemble.py TEMPO)",
    "sections": {},
}
with tempfile.TemporaryDirectory() as td:
    for s in json.loads(script.read_text())["sections"]:
        tmp = Path(td) / f"{s['id']}.wav"
        shutil.copy(wav_dir / f"{s['id']}.wav", tmp)
        t = transcribe(api, tmp)
        e, n, diff = wer(s["tts"], t)
        res["sections"][s["id"]] = {"word_errors": e, "words": n, "diff": diff, "transcript": t}
        print(s["id"], e, n, diff, flush=True)
res["requests"] = api.requests
res["total_word_errors"] = sum(v["word_errors"] for v in res["sections"].values())
out.write_text(json.dumps(res, indent=2) + "\n")
print(res["requests"], res["total_word_errors"])
