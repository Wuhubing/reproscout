"""Synthetic retained runs for study-mode tests.

Everything here is invented: titles, questions, artifacts, values, line numbers, lessons, and
answers. No real run, case, or study-key content is used.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

LESSON_BODY = "SYNTHETIC LESSON BODY: always read the synthetic manual twice."
SNAPSHOT_BODY = "Synthetic approved snapshot lesson: prefer the synthetic loader."
INSTRUCTIONS = "You are a synthetic reproduction agent. Cite computed output."


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        path.write_bytes(value)
    elif isinstance(value, str):
        path.write_text(value)
    else:
        path.write_text(json.dumps(value, indent=2))


def _index(run: Path, entries: dict) -> None:
    index = {}
    for name, meta in entries.items():
        index[name] = {"sha256": hashlib.sha256((run / name).read_bytes()).hexdigest(), **meta}
    _write(run / "artifact-index.json", index)


def _trajectory(system: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": "Synthetic task prompt."},
            {"role": "assistant", "content": "Listing synthetic files."},
        ]
    }


def _png() -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (40, 20), (90, 120, 200)).save(buffer, format="PNG")
    return buffer.getvalue()


def workspace_ok(run: Path) -> None:
    """Workspace-format run with an answer, a prior review, a score, and a loaded lesson."""
    _write(
        run / "manifest.json",
        {
            "title": "Synthetic loss demo",
            "task_id": "syn-ok",
            "questions": {"q1": "What loss does the demo print?", "q2": "What score is printed?"},
            "answer_types": {"q1": "number", "q2": "number"},
        },
    )
    _write(run / "artifacts/step-001.stdout.txt", "synthetic header\nloss: 7.25\nscore: 0.61\n")
    meta = {"kind": "command_stdout", "execution_id": 1, "verified_execution": True}
    _index(run, {"artifacts/step-001.stdout.txt": meta})
    ev = "artifacts/step-001.stdout.txt"
    _write(
        run / "submission.json",
        {
            "q1": {"value": 7.25, "evidence": [{"artifact": ev, "line_start": 2, "line_end": 2}]},
            "q2": {"value": 0.61, "evidence": [{"artifact": ev, "line_start": 3, "line_end": 3}]},
        },
    )
    _write(
        run / "execution-ledger.json",
        [
            {"operation": "execute_author", "execution_id": 1, "status": "started", "path": "/x"},
            {"operation": "execute_author", "execution_id": 1, "status": "succeeded"},
        ],
    )
    _write(
        run / "source-audit.json", {"checked_files": 3, "unchanged": True, "changed_or_missing": []}
    )
    _write(
        run / "summary.json",
        {
            "status": "success",
            "seconds": 3.0,
            "evaluation": {"question_correct": {"q1": True, "q2": False}, "solved": False},
            "fidelity": {"answer_solved": False, "execution_fidelity": "verified"},
        },
    )
    _write(run / "diagnosis.json", {"schema_version": "1.0", "status": "provisional"})
    review = {"reviewer": "synthetic-reviewer", "reviewer_kind": "human", "questions": {}}
    _write(run / "manual-review.json", review)
    _write(run / "review-history.json", [review])
    _write(run / "review-assessment.json", {"manual_review": review})
    _write(
        run / "lessons-snapshot.json",
        [{"id": "syn-lesson", "content": SNAPSHOT_BODY, "source_run": "syn", "reviewer": "x"}],
    )
    _write(run / "trajectory.json", _trajectory(INSTRUCTIONS + SNAPSHOT_BODY))
    _write(run / "report.html", "<p>synthetic</p>")


def historical_changed(run: Path) -> None:
    """Historical run: no controlled ledger, one changed author file, score-only diagnosis."""
    _write(
        run / "manifest.json",
        {
            "title": "Synthetic notebook demo",
            "task_id": "syn-hist",
            "questions": {"q1": "Report the synthetic accuracy."},
            "answer_types": {"q1": "number"},
        },
    )
    for step, command in ((5, "ls /code"), (6, "sed -i s/a/b/ /code/syn_loader.py"), (7, "run")):
        _write(run / f"artifacts/step-00{step}.stdout.txt", f"output {step}\n" * 5)
        _write(run / f"step-00{step}.json", {"command": command, "exit_code": 0})
    _index(
        run,
        {
            f"artifacts/step-00{s}.stdout.txt": {"kind": "command_stdout", "step": s}
            for s in (5, 6, 7)
        },
    )
    _write(
        run / "submission.json",
        {
            "q1": {
                "value": 0.42,
                "evidence": [
                    {"artifact": "artifacts/step-007.stdout.txt", "line_start": 4, "line_end": 5}
                ],
            }
        },
    )
    _write(
        run / "source-audit.json",
        {"checked_files": 6, "unchanged": False, "changed_or_missing": ["/code/syn_loader.py"]},
    )
    _write(
        run / "summary.json",
        {"status": "success", "evaluation": {"question_correct": {"q1": True}, "solved": True}},
    )
    _write(run / "diagnosis.json", {"label": None, "status": "solved", "note": "nothing failed"})
    _write(run / "retry-context.json", {"previous": "synthetic earlier outcome"})
    _write(run / "lessons.md", LESSON_BODY)
    system = (
        INSTRUCTIONS
        + "\nFrozen development lessons:\n# Synthetic lessons\n"
        + LESSON_BODY
        + "\nPublic answer type contracts (null allowed with blocker evidence):\n"
        + '{"q1": "number"}'
    )
    _write(run / "trajectory.json", _trajectory(system))
    _write(run / "report.html", "<p>synthetic</p>")


def workspace_blocked(run: Path) -> None:
    """Workspace-format blocked attempt: no answer, one failed execution, a blocker."""
    _write(
        run / "manifest.json",
        {
            "title": "Synthetic download demo",
            "task_id": "syn-blocked",
            "questions": {"q1": "Report the synthetic total."},
            "answer_types": {"q1": "number"},
        },
    )
    lines = [f"synthetic trace line {i}" for i in range(1, 41)]
    lines[29] = "SyntheticError: could not resolve synthetic.invalid"
    _write(run / "artifacts/step-002.stderr.txt", "\n".join(lines) + "\n")
    _write(run / "artifacts/step-001.stdout.txt", "prepared\n")
    _index(
        run,
        {
            "artifacts/step-001.stdout.txt": {
                "kind": "command_stdout",
                "execution_id": 1,
                "verified_execution": True,
            },
            "artifacts/step-002.stderr.txt": {"kind": "command_stderr", "execution_id": 3},
        },
    )
    _write(
        run / "execution-ledger.json",
        [
            {"operation": "execute_author", "execution_id": 1, "status": "started"},
            {"operation": "execute_author", "execution_id": 1, "status": "succeeded"},
            {"operation": "execute_author", "execution_id": 3, "status": "started"},
            {"operation": "execute_author", "execution_id": 3, "status": "failed"},
        ],
    )
    _write(
        run / "source-audit.json", {"checked_files": 5, "unchanged": True, "changed_or_missing": []}
    )
    _write(run / "summary.json", {"status": "success"})
    _write(
        run / "blocker.json",
        {
            "kind": "offline_dependency",
            "evidence": [
                {"artifact": "artifacts/step-002.stderr.txt", "line_start": 30, "line_end": 30}
            ],
            "reason": "A synthetic dependency was unreachable.",
            "next_action": "Provide the synthetic dependency.",
        },
    )
    _write(run / "diagnosis.json", {"schema_version": "1.0", "status": "provisional"})
    _write(run / "review-assessment.json", {})
    _write(run / "trajectory.json", _trajectory(INSTRUCTIONS))
    _write(run / "report.html", "<p>synthetic</p>")


def historical_figure(run: Path) -> None:
    """Historical run citing a generated image."""
    _write(
        run / "manifest.json",
        {
            "title": "Synthetic figure demo",
            "task_id": "syn-fig",
            "questions": {"q1": "fig Which synthetic group is higher?"},
            "answer_types": {"q1": "string"},
        },
    )
    _write(run / "artifacts/step-004.png", _png())
    _index(
        run,
        {
            "artifacts/step-004.png": {
                "kind": "image",
                "execution_id": 1,
                "verified_execution": True,
            }
        },
    )
    _write(
        run / "submission.json",
        {"q1": {"value": "Alpha", "evidence": [{"artifact": "artifacts/step-004.png"}]}},
    )
    _write(
        run / "execution-ledger.json",
        [
            {"operation": "execute_author", "execution_id": 1, "status": "started"},
            {"operation": "execute_author", "execution_id": 1, "status": "succeeded"},
        ],
    )
    _write(
        run / "source-audit.json", {"checked_files": 2, "unchanged": True, "changed_or_missing": []}
    )
    _write(
        run / "summary.json",
        {"status": "success", "evaluation": {"question_correct": {"q1": True}, "solved": True}},
    )
    _write(run / "diagnosis.json", {"label": None, "status": "solved"})
    _write(run / "trajectory.json", _trajectory(INSTRUCTIONS))
    _write(run / "report.html", "<p>synthetic</p>")


RUNS = {
    "W": ("reports/workspace-runs/syn-ok-run", workspace_ok),
    "H": ("reports/runs/syn-hist-run", historical_changed),
    "B": ("reports/workspace-runs/syn-blocked-run", workspace_blocked),
    "F": ("reports/runs/syn-fig-run", historical_figure),
}
SPEC = {
    "seed": 3,
    "order": {"first": ["W"], "shuffle": ["H", "B"], "before": [["H", "B"]], "last": ["F"]},
    "cases": [
        {"label": "W", "source": RUNS["W"][0], "question_id": "q1", "warmup": True},
        {"label": "H", "source": RUNS["H"][0], "question_id": "q1", "answer": "SYNTHETIC-SECRET"},
        {"label": "B", "source": RUNS["B"][0], "question_id": "q1"},
        {"label": "F", "source": RUNS["F"][0], "question_id": "q1"},
    ],
}
# Synthetic summarizer key matching the built order W, H, B, F -> case-1..case-4.
KEY = {
    "seed": 3,
    "cases": [
        {
            "case": "case-1",
            "label": "W",
            "role": "w",
            "warmup": True,
            "decision_diagnostic": {"accept": "Y", "reject": "N", "unsure": "partial"},
        },
        {
            "case": "case-2",
            "label": "H",
            "role": "h",
            "decision_diagnostic": {"accept": "N", "reject": "Y", "unsure": "partial"},
        },
        {
            "case": "case-3",
            "label": "B",
            "role": "b",
            "key_evidence": ["artifacts/step-002.stderr.txt lines 30-30", "prose only"],
            "decision_diagnostic": {"accept": "Y", "reject": "N", "unsure": "partial"},
        },
        {
            "case": "case-4",
            "label": "F",
            "role": "f",
            "decision_diagnostic": {"accept": "Y", "reject": "partial", "unsure": "partial"},
        },
    ],
}


def make_root(base: Path) -> Path:
    """Repository-like root with synthetic retained runs and a private spec."""
    for source, build in RUNS.values():
        build(base / source)
    (base / "private").mkdir(exist_ok=True)
    (base / "private/spec.json").write_text(json.dumps(SPEC))
    return base / "private/spec.json"
