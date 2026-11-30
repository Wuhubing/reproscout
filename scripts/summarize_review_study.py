"""Summarize filled independent-review session logs (formative study, n=1-2).

    uv run python scripts/summarize_review_study.py \
        --key private/review-study/case-key.json private/review-study/session-log.csv

Writes reports/independent-review-study.json and docs/independent-review-study.md.
Rows whose found_evidence and decision are both blank are treated as not yet run. Only rows
with an explicit facilitator judgement (facilitator_judgement) count toward ground-truth
totals; others are reported as unscored. The decision-only comparison is a diagnostic.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private/review-study"
DEFAULT_KEY = PRIVATE / "case-key.json"
DEFAULT_JSON = ROOT / "reports/independent-review-study.json"
DEFAULT_DOC = ROOT / "docs/independent-review-study.md"

COLUMNS = [
    "participant",
    "prior_exposure",
    "case",
    "found_evidence",
    "seconds_to_find",
    "decision",
    "numeric_support",
    "original_execution_support",
    "next_step",
    "reason",
    "facilitator_judgement",
    "stuck_point",
    "hints_given",
    "hint_text",
]
FOUND = {"Y", "N"}
DECISIONS = ("accept", "reject", "unsure")
SUPPORT = {"", "Y", "N", "unsure", "na"}
MATCHES = ("Y", "partial", "N")
NO_REASON = "no reason supplied"
MOVE_ON = "move-on prompt"
UNAIDED_RULE = (
    "A row is unaided only if it received zero substantive hints. The neutral move-on prompt "
    f"('{MOVE_ON}') is not counted as help but is counted and reported."
)
SCOPE = (
    "Formative study with n={n} independent researcher(s). It shows where reviewers got stuck; "
    "it is not a usability claim, and no comparison with an ordinary review workflow was done. "
    "Cases use two report layouts (newer workspace review reports and historical evidence "
    "reports), so findings are not about one uniform interface."
)


class LogError(ValueError):
    pass


def default_logs() -> list[Path]:
    return sorted(PRIVATE.glob("session-log*.csv"))


def read_rows(paths: list[Path]) -> list[dict]:
    rows, seen = [], set()
    for path in paths:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise LogError(f"{path}: missing columns {missing}")
            for number, raw in enumerate(reader, start=2):
                row = {k: (raw.get(k) or "").strip() for k in COLUMNS}
                if not row["found_evidence"] and not row["decision"]:
                    continue
                where = f"{path.name}:{number}"
                row = validate(row, where)
                ident = (row["participant"], row["case"])
                if ident in seen:
                    raise LogError(f"{where}: duplicate row for {ident}")
                seen.add(ident)
                rows.append(row)
    return rows


def validate(row: dict, where: str) -> dict:
    for field in ("participant", "case", "prior_exposure"):
        if not row[field]:
            raise LogError(f"{where}: {field} is required (use 'none' for no prior exposure)")
    if row["found_evidence"] not in FOUND:
        raise LogError(f"{where}: found_evidence must be Y or N")
    row["decision"] = row["decision"].lower()
    if row["decision"] not in DECISIONS:
        raise LogError(f"{where}: decision must be accept, reject or unsure")
    if not row["reason"]:
        raise LogError(f"{where}: reason is required; write '{NO_REASON}' if none was given")
    for field in ("numeric_support", "original_execution_support"):
        if row[field] not in SUPPORT:
            raise LogError(f"{where}: {field} must be Y, N, unsure, na or blank")
    if row["facilitator_judgement"] and row["facilitator_judgement"] not in MATCHES:
        raise LogError(f"{where}: facilitator_judgement must be Y, partial, N or blank")
    if row["facilitator_judgement"] == "Y" and row["reason"].lower() == NO_REASON:
        raise LogError(f"{where}: a Y judgement needs a supporting reason")
    try:
        seconds = float(row["seconds_to_find"]) if row["seconds_to_find"] else None
        hints = int(row["hints_given"]) if row["hints_given"] else 0
    except ValueError as error:
        raise LogError(f"{where}: {error}") from None
    if seconds is not None and (not math.isfinite(seconds) or seconds < 0):
        raise LogError(f"{where}: seconds_to_find must be a finite nonnegative number")
    if seconds is not None and row["found_evidence"] == "N":
        raise LogError(f"{where}: leave seconds_to_find blank when evidence was not found")
    if hints < 0:
        raise LogError(f"{where}: hints_given must be nonnegative")
    if hints and not row["hint_text"]:
        raise LogError(f"{where}: record what was said in hint_text when hints_given > 0")
    entries = [h.strip() for h in row["hint_text"].split(";") if h.strip()]
    if len(entries) != hints:
        raise LogError(
            f"{where}: hint_text must list exactly hints_given entries separated by ';' "
            f"(found {len(entries)}, expected {hints})"
        )
    move_on = sum(h.lower() == MOVE_ON for h in entries)
    row["seconds_to_find"], row["hints_given"] = seconds, hints
    row["move_on_prompts"], row["substantive_hints"] = move_on, hints - move_on
    return row


def tally(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["judgement"] != "unscored"]
    return {
        "rows": len(rows),
        "scored": len(scored),
        "unscored": len(rows) - len(scored),
        "judgement": {m: sum(r["judgement"] == m for r in scored) for m in MATCHES},
        "found_evidence": sum(r["found_evidence"] == "Y" for r in rows),
        "hints_given": sum(r["hints_given"] for r in rows),
        "move_on_prompts": sum(r["move_on_prompts"] for r in rows),
        "substantive_hints": sum(r["substantive_hints"] for r in rows),
        "rows_with_substantive_help": sum(r["substantive_hints"] > 0 for r in rows),
    }


def summarize(rows: list[dict], key: dict) -> dict:
    cases = {c["case"]: c for c in key["cases"]}
    unknown = sorted({r["case"] for r in rows} - set(cases))
    if unknown:
        raise LogError(f"unknown case(s) {unknown}; expected {sorted(cases)}")
    for row in rows:
        case = cases[row["case"]]
        if case.get("requires_next_step") and row["facilitator_judgement"] == "Y":
            if not row["next_step"]:
                raise LogError(
                    f"{row['participant']} {row['case']}: Y requires a recorded next_step"
                )
        diagnostic = case["decision_diagnostic"][row["decision"]]
        if case.get("requires_next_step") and not row["next_step"] and diagnostic == "Y":
            diagnostic = "partial"
        row["decision_only_diagnostic"] = diagnostic
        row["judgement"] = row["facilitator_judgement"] or "unscored"
        expected = case.get("expected", {})
        row["support_agreement"] = {
            f: (row[f] == expected[f]) if row[f] and f in expected else None
            for f in ("numeric_support", "original_execution_support")
        }
    participants = sorted({r["participant"] for r in rows})
    per_case = []
    for name, case in cases.items():
        subset = [r for r in rows if r["case"] == name]
        times = [r["seconds_to_find"] for r in subset if r["seconds_to_find"] is not None]
        per_case.append(
            {
                "case": name,
                "label": case["label"],
                "role": case.get("role", ""),
                "warmup": bool(case.get("warmup")),
                **tally(subset),
                "median_seconds_to_find": statistics.median(times) if times else None,
                "decisions": {d: sum(r["decision"] == d for r in subset) for d in DECISIONS},
                "decision_only_diagnostic": {
                    m: sum(r["decision_only_diagnostic"] == m for r in subset) for m in MATCHES
                },
                "support_agreement": {
                    f: sum(r["support_agreement"][f] is True for r in subset)
                    for f in ("numeric_support", "original_execution_support")
                },
            }
        )
    warm = {c["case"] for c in key["cases"] if c.get("warmup")}
    return {
        "status": "completed" if rows else "sessions_not_yet_run",
        "participants": len(participants),
        "scope": SCOPE.format(n=len(participants)),
        "case_key_seed": key.get("seed"),
        "assistance_rule": UNAIDED_RULE,
        "main_totals": tally([r for r in rows if r["case"] not in warm]),
        "unaided_subset_totals": tally(
            [r for r in rows if r["case"] not in warm and r["substantive_hints"] == 0]
        ),
        "warmup_totals": tally([r for r in rows if r["case"] in warm]),
        "per_case": per_case,
        "per_participant": [
            {
                "participant": p,
                "prior_exposure": sorted(
                    {r["prior_exposure"] for r in rows if r["participant"] == p}
                ),
                **tally([r for r in rows if r["participant"] == p]),
            }
            for p in participants
        ],
        "stuck_points": [
            {"participant": r["participant"], "case": r["case"], "stuck_point": r["stuck_point"]}
            for r in rows
            if r["stuck_point"]
        ],
        "hints": [
            {"participant": r["participant"], "case": r["case"], "hint_text": r["hint_text"]}
            for r in rows
            if r["hint_text"]
        ],
        "rows": rows,
    }


def placeholder() -> dict:
    return {
        "status": "sessions_not_yet_run",
        "participants": 0,
        "note": "Placeholder. Case roles and the study key are kept private until sessions finish.",
    }


def cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def judgement_text(t: dict) -> str:
    j = t["judgement"]
    return (
        f"{j['Y']} / {j['partial']} / {j['N']} of {t['scored']} scored ({t['unscored']} unscored)"
    )


def markdown(summary: dict) -> str:
    lines = ["# Independent review study", ""]
    if summary["status"] != "completed":
        return "\n".join(
            lines
            + [
                "**Status: sessions not yet run.** This page is a placeholder generated by "
                "`scripts/summarize_review_study.py`.",
                "",
                "Participant materials are in `deliverables/review-study/` (offline report pack, "
                "ZIP, instructions) together with a generic facilitator protocol template. The "
                "case key and session logs are kept outside the repository until sessions finish.",
                "",
            ]
        )
    m, u, w = summary["main_totals"], summary["unaided_subset_totals"], summary["warmup_totals"]
    lines += [
        summary["scope"],
        "",
        "Ground-truth judgements are the facilitator's reason-aware scores (Y / partial / N). "
        "Rows without an explicit judgement are reported as unscored and excluded from those "
        "counts. The decision-only comparison is a diagnostic, not a score.",
        "",
        f"- Main (non-warm-up) cases, which may include assisted rows: evidence found in "
        f"{m['found_evidence']} of {m['rows']}; judgement {judgement_text(m)}; "
        f"{m['rows_with_substantive_help']} row(s) with substantive help "
        f"({m['substantive_hints']} substantive hint(s), {m['move_on_prompts']} move-on "
        "prompt(s)).",
        f"- Unaided subset of main cases: evidence found in {u['found_evidence']} of "
        f"{u['rows']}; judgement {judgement_text(u)}; move-on prompts {u['move_on_prompts']}. "
        f"{summary['assistance_rule']}",
        f"- Warm-up: evidence found in {w['found_evidence']} of {w['rows']}; judgement "
        f"{judgement_text(w)}.",
        "",
        "## Per case",
        "",
        "| Case | Type | Sessions | Found evidence | Median s to find | Accept / reject / unsure "
        "| Judgement Y / partial / N (scored, unscored) | Decision-only diagnostic Y / partial / N "
        "| Hints |",
        "|---|---|---:|---:|---:|---|---|---|---:|",
    ]
    for c in summary["per_case"]:
        if not c["rows"]:
            continue
        d, x = c["decisions"], c["decision_only_diagnostic"]
        median = "" if c["median_seconds_to_find"] is None else f"{c['median_seconds_to_find']:.0f}"
        role = cell(c["role"]) + (" (warm-up)" if c["warmup"] else "")
        lines.append(
            f"| {c['case']} | {role} | {c['rows']} | {c['found_evidence']} | {median} | "
            f"{d['accept']} / {d['reject']} / {d['unsure']} | {judgement_text(c)} | "
            f"{x['Y']} / {x['partial']} / {x['N']} | {c['hints_given']} |"
        )
    lines += ["", "## Per participant", ""]
    lines += ["| Participant | Prior exposure | Cases | Found evidence | Judgement | Hints |"]
    lines += ["|---|---|---:|---:|---|---:|"]
    for p in summary["per_participant"]:
        lines.append(
            f"| {cell(p['participant'])} | {cell('; '.join(p['prior_exposure']))} | {p['rows']} | "
            f"{p['found_evidence']} | {judgement_text(p)} | {p['hints_given']} |"
        )
    lines += ["", "## Stuck points (participants' words)", ""]
    lines += [
        f"- {cell(s['participant'])}, {s['case']}: {cell(s['stuck_point'])}"
        for s in summary["stuck_points"]
    ] or ["- None recorded."]
    lines += ["", "## Hints given (facilitator's words)", ""]
    lines += [
        f"- {cell(h['participant'])}, {h['case']}: {cell(h['hint_text'])}" for h in summary["hints"]
    ] or ["- None."]
    lines += ["", "## What changed in response", "", "_To be written after the sessions._", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("logs", nargs="*", type=Path)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--doc", type=Path, default=DEFAULT_DOC)
    args = parser.parse_args()
    logs = args.logs or default_logs()
    rows = read_rows(logs)
    if not rows:
        summary = placeholder()
    elif not args.key.is_file():
        raise SystemExit(f"case key not found: {args.key}")
    else:
        summary = summarize(rows, json.loads(args.key.read_text()))
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(summary, indent=2) + "\n")
    args.doc.write_text(markdown(summary))
    print(f"{summary['status']}: {summary['participants']} participant(s)")


if __name__ == "__main__":
    main()
