"""Build the web-app study workspace for the guided independent review study.

Copies the retained runs named in a PRIVATE case specification into a separate workspace
(default ``private/review-study/workspace``, gitignored) that ``reproscout serve --study``
opens. Each case becomes ``reports/workspace-runs/case-N`` so workspace-format and
historical ``reports/runs`` runs display in the same current UI. Study copies have:

- prior adjudication removed (manual-review / review-history / review-import);
- the scorer's correctness removed (evaluation, solved flags, per-question correct) and a
  historical diagnosis that only restates the score replaced by a neutral "not recorded";
- retry context, lesson snapshots, and loaded-lesson text in the trace removed (lessons are
  hidden in study mode, and they can restate earlier outcomes);
- the review assessment and report regenerated with ReproScout's standard functions.

Evidence artifacts, execution ledgers, source audits, blocker records, and traces are copied
unchanged. The originals under ``reports/`` are never modified. This script contains no case
answers; ``study.json`` in the output lists only neutral labels, run ids, and question ids.

    uv run python scripts/build_review_study_workspace.py \
        --spec private/review-study/case-spec.json --out private/review-study/workspace
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from reproscout.study import LESSON_MARKER, SCORER_KEYS, hidden_paths, redact, strip_lessons

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SPEC = ROOT / "private/review-study/case-spec.json"
DEFAULT_OUT = ROOT / "private/review-study/workspace"

# Files that restate prior adjudication, earlier outcomes, or lesson text.
DROPPED = (
    "manual-review.json",
    "review-history.json",
    "review-import.json",
    "retry-context.json",
    "lessons.md",
    "report.html",
    "review-assessment.json",
    "compose.yaml",
)
REDACTED_FILES = (
    "summary.json",
    "fidelity-assessment.json",
    "config.json",
    "generated-output-provenance.json",
    "manifest.json",
)
NEUTRAL_DIAGNOSIS = {
    "label": None,
    "status": "not_recorded",
    "primary_cause": "No diagnosis was recorded for this run.",
    "contributors": [],
    "next_actions": [],
    "human_confirmed": False,
    "note": "This run format did not record a failure diagnosis.",
}


class StudyBuildError(RuntimeError):
    pass


def _pack():
    spec = importlib.util.spec_from_file_location(
        "build_review_study_pack", ROOT / "scripts/build_review_study_pack.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n")


def study_copy(source: Path, target: Path) -> dict:
    """Copy one retained run into the study workspace and sanitize it."""
    from reproscout.reporting import report

    shutil.copytree(source, target, ignore=shutil.ignore_patterns("logs", "*.eval", *DROPPED))
    for name in REDACTED_FILES:
        path = target / name
        if path.is_file():
            write_json(path, redact(json.loads(path.read_text()), SCORER_KEYS))
    # Loaded lessons are hidden in study mode: drop snapshots and strip them from the trace.
    snapshot = target / "lessons-snapshot.json"
    contents = []
    if snapshot.is_file():
        contents = [
            r.get("content") for r in json.loads(snapshot.read_text()) if isinstance(r, dict)
        ]
        write_json(snapshot, [])
    trajectory = target / "trajectory.json"
    if trajectory.is_file():
        write_json(trajectory, strip_lessons(json.loads(trajectory.read_text()), contents))
    diagnosis = target / "diagnosis.json"
    if diagnosis.is_file():
        record = json.loads(diagnosis.read_text())
        # Historical runs recorded "solved" from the score; that is correctness, not a diagnosis.
        if record.get("status") == "solved" or not record.get("schema_version"):
            write_json(diagnosis, NEUTRAL_DIAGNOSIS)
    report(target)
    if trajectory.is_file() and LESSON_MARKER in trajectory.read_text():
        raise StudyBuildError(f"{target.name}: loaded-lesson text survived in the trace")
    assessment = json.loads((target / "review-assessment.json").read_text())
    if assessment.get("manual_review") or assessment.get("review_history"):
        raise StudyBuildError(f"{target.name}: prior adjudication survived sanitizing")
    for name in ("review-assessment.json", *REDACTED_FILES, "diagnosis.json"):
        path = target / name
        if path.is_file():
            left = hidden_paths(json.loads(path.read_text()), SCORER_KEYS)
            # The assessment schema always has per-question "correct"; it must be null.
            if name == "review-assessment.json":
                left = [p for p in left if not p.endswith("/correct")]
                if any(q.get("correct") is not None for q in assessment["questions"].values()):
                    raise StudyBuildError(f"{target.name}: per-question correctness survived")
            if left:
                raise StudyBuildError(f"{target.name}/{name}: scorer fields survived: {left}")
    return {
        "source_report_sha256": sha256(source / "report.html")
        if (source / "report.html").is_file()
        else None,
        "dropped": sorted(n for n in DROPPED if (source / n).exists()),
        "format": "workspace" if (source / "review-assessment.json").is_file() else "historical",
    }


def build(root: Path, spec_path: Path, out: Path) -> dict:
    pack = _pack()
    spec = pack.load_spec(spec_path)
    out = out.resolve()
    private = (root / "private").resolve()
    if not out.is_relative_to(private):
        raise StudyBuildError(f"study workspace must be under {private} (gitignored)")
    if out.exists():
        marker = out / "study.json"
        if not marker.is_file():
            raise StudyBuildError(f"{out} exists and is not a study workspace; refusing to replace")
        shutil.rmtree(out)
    runs = out / "reports/workspace-runs"
    runs.mkdir(parents=True)
    by_label = {c["label"]: c for c in spec["cases"]}
    order_spec = spec.get("order", {"shuffle": list(by_label)})
    order = pack.case_order(order_spec, int(spec.get("seed", 0)))
    cases, provenance = [], []
    for number, label in enumerate(order, start=1):
        case = by_label[label]
        source = (root / case["source"]).resolve()
        if not source.is_relative_to((root / "reports").resolve()) or not source.is_dir():
            raise StudyBuildError(f"case source not found under reports/: {case['source']}")
        name = f"case-{number}"
        note = study_copy(source, runs / name)
        manifest = json.loads((runs / name / "manifest.json").read_text())
        if case["question_id"] not in manifest.get("questions", {}):
            raise StudyBuildError(f"{name}: question {case['question_id']} not in manifest")
        cases.append(
            {
                "case": name,
                "label": f"Case {number}",
                "run_id": name,
                "question_id": case["question_id"],
                "warmup": bool(case.get("warmup")),
                "optional": bool(case.get("optional", label in order_spec.get("last", []))),
            }
        )
        provenance.append({"case": name, "source": case["source"], **note})
    write_json(out / "study.json", {"schema_version": "1.0", "cases": cases})
    # Facilitator-only provenance; the server never reads or serves this file.
    write_json(
        out / "build-provenance.json",
        {"spec_sha256": sha256(spec_path), "seed": spec.get("seed"), "cases": provenance},
    )
    return {"out": str(out), "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    try:
        result = build(ROOT, args.spec.resolve(), args.out)
    except (StudyBuildError, RuntimeError) as error:
        sys.exit(f"error: {error}")
    for case in result["cases"]:
        extra = " (practice)" if case["warmup"] else " (optional)" if case["optional"] else ""
        print(f"{case['label']}: {case['run_id']} {case['question_id']}{extra}")
    print(f"Study workspace: {result['out']}")


if __name__ == "__main__":
    main()
