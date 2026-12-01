"""Summarize filled independent-review session logs (formative study, n=1-2).

    uv run python scripts/summarize_review_study.py \
        --key private/review-study/case-key.json \
        --sessions private/review-study/sessions private/review-study/session-log.csv

Writes reports/independent-review-study.json and docs/independent-review-study.md.
Output is public by default: an allowlist of pseudonymous scores and derived interaction
measures. Free-text responses (reason, next step), raw facilitator notes and raw session ids
are dropped; scorer notes come only from ``--notes`` (reviewed paraphrases keyed
``participant/case``). ``--full`` writes everything, for private use only.
Rows whose found_evidence and decision are both blank are treated as not yet run. Only rows
with an explicit facilitator judgement (facilitator_judgement) count toward ground-truth
totals; others are reported as unscored. The decision-only comparison is a diagnostic.

Rounds are reported separately (CSV column ``study_round``; blank means ``pilot-static``):
``pilot-static`` is the offline report pack, ``web-guided`` the study mode of the web app
(``reproscout serve --study``). For web-guided rows the interaction logs (JSONL under
``--sessions``) supply found_evidence (did the participant open the cited output at the cited
lines; for a case with no citation, a key-evidence artifact named in the key), the time to
it, and the submitted answers; the facilitator's CSV supplies prior exposure, the judgement,
stuck points, and hints. ``--label p1=W1`` renames a logged participant id in every output
(for example to avoid a clash with a pilot id). Hand-written text in an existing ``--doc``
outside the generated markers is kept when the page is regenerated. ``author-self`` (and ``author-self-2`` …) rehearsal rows are reported apart from independent
participants and never enter their totals.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private/review-study"
DEFAULT_KEY = PRIVATE / "case-key.json"
DEFAULT_JSON = ROOT / "reports/independent-review-study.json"
DEFAULT_DOC = ROOT / "docs/independent-review-study.md"
DEFAULT_SESSIONS = PRIVATE / "sessions"
ROUNDS = ("pilot-static", "web-guided")
AUTHOR_SELF = "author-self"


# A participant who had already taken an earlier round (prior_exposure starting with this
# prefix) is reported apart and never counted as a first-exposure independent reviewer.
REPEAT_PREFIX = "repeat participant"
REPEAT_NOTE = (
    "Repeat participant: the same person as an earlier-round participant. Reported apart from "
    "first-exposure reviewers and excluded from their totals; changes from the earlier round "
    "are confounded by learning from it and by any exposure it gave to the case types."
)


def is_repeat(row: dict) -> bool:
    return row.get("prior_exposure", "").lower().startswith(REPEAT_PREFIX)


def is_author(participant: str) -> bool:
    """author-self, or author-self-2 etc. for repeated rehearsals."""
    return participant == AUTHOR_SELF or participant.startswith(AUTHOR_SELF + "-")


LOG_FIELDS = (
    "found_evidence",
    "seconds_to_find",
    "decision",
    "numeric_support",
    "original_execution_support",
    "next_step",
    "reason",
)
SUPPORT_CODE = {
    "supported": "Y",
    "not_supported": "N",
    "uncertain": "unsure",
    "no_claimed_value": "na",
}
KEY_ARTIFACT = re.compile(
    r"(artifacts/[\w.-]+?)(?:\.html)?(?:#L(\d+)(?: and #L(\d+))?| lines (\d+)-(\d+))?(?=\s|$|[),;])"
)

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
    "A row is unaided only if the facilitator recorded zero substantive hints for it; rows "
    "with no assistance record are reported as unknown and excluded. The neutral move-on "
    f"prompt ('{MOVE_ON}') is not counted as help but is counted and reported."
)
SCOPE = (
    "Formative study with n={n} independent researcher(s). It shows where reviewers got stuck; "
    "it is not a usability claim, and no comparison with an ordinary review workflow was done. "
    "Cases use two report layouts (newer workspace review reports and historical evidence "
    "reports), so findings are not about one uniform interface."
)
SCOPE_REPEAT = (
    "Repeat participant(s), n={n}: not first exposure, so not an independent first-time "
    "review; shown only for comparison and never pooled. All cases were shown in the web "
    "app's study mode, which states the task and a generic review checklist and hides the "
    "reference scorer."
)
SCOPE_WEB = (
    "Formative study with n={n} first-exposure independent researcher(s). It shows where reviewers got stuck; "
    "it is not a usability claim, and no comparison with an ordinary review workflow was done. "
    "All cases were shown in the web app's study mode, which states the task and a generic "
    "review checklist and hides the reference scorer."
)
ASSISTANCE = ("aided", "unaided", "unknown")
# The stuck_point column holds the facilitator's notes (including scorer notes); a
# participant's own words appear there only inside quotation marks.
STUCK_HEADING = (
    "Stuck points and scorer notes (facilitator's notes; participants' words only in quotes)"
)
PUBLIC_STUCK_HEADING = "Scorer notes (facilitator's paraphrases; no participant quotations)"
# Public output is an allowlist: free-text responses (reason, next step), raw facilitator
# notes, and raw session identifiers never leave the private logs.
PUBLIC_ROW_FIELDS = (
    "participant",
    "prior_exposure",
    "first_exposure",
    "case",
    "study_round",
    "found_evidence",
    "seconds_to_find",
    "decision",
    "numeric_support",
    "original_execution_support",
    "facilitator_judgement",
    "judgement",
    "decision_only_diagnostic",
    "support_agreement",
    "hints_given",
    "move_on_prompts",
    "substantive_hints",
    "assistance",
)
PRIVATE_LOG_FIELDS = ("session",)
GENERATED_BEGIN = "<!-- BEGIN GENERATED: scripts/summarize_review_study.py -->"
GENERATED_END = "<!-- END GENERATED -->"


def assistance_sentence(rows: list[dict]) -> str:
    """Guidance statement derived only from what the facilitator recorded."""
    count = {a: sum(r["assistance"] == a for r in rows) for a in ASSISTANCE}
    move_on = sum(r["move_on_prompts"] or 0 for r in rows)
    return (
        f"Recorded facilitator help: {count['aided']} row(s) with substantive help; "
        f"{count['unaided']} row(s) with none beyond {move_on} neutral move-on prompt(s); "
        f"{count['unknown']} row(s) without an assistance record, which are excluded from the "
        "unaided subset."
    )


class LogError(ValueError):
    pass


def default_logs() -> list[Path]:
    return sorted(PRIVATE.glob("session-log*.csv"))


def read_rows(paths: list[Path], sessions: dict | None = None) -> list[dict]:
    """CSV rows, with web-guided rows completed from interaction logs (``read_sessions``)."""
    sessions = dict(sessions or {})
    rows, seen = [], set()

    def add(row, where):
        if not row["found_evidence"] and not row["decision"]:
            return
        row = validate(row, where)
        ident = (row["study_round"], row["participant"], row["case"])
        if ident in seen:
            raise LogError(f"{where}: duplicate row for {ident}")
        seen.add(ident)
        rows.append(row)

    for path in paths:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise LogError(f"{path}: missing columns {missing}")
            for number, raw in enumerate(reader, start=2):
                row = {k: (raw.get(k) or "").strip() for k in COLUMNS}
                row["study_round"] = (raw.get("study_round") or "").strip() or ROUNDS[0]
                where = f"{path.name}:{number}"
                if row["study_round"] not in ROUNDS:
                    raise LogError(f"{where}: study_round must be one of {ROUNDS}")
                if row["study_round"] == "web-guided":
                    logged = sessions.pop((row["participant"], row["case"]), None)
                    if logged:
                        row.update(logged["fields"])
                        row["log"] = logged["log"]
                add(row, where)
    # Logged submissions without a facilitator row: prior exposure and judgement unrecorded.
    for (participant, case), logged in sorted(sessions.items()):
        row = {k: "" for k in COLUMNS}
        row.update(participant=participant, case=case, prior_exposure="not recorded")
        row.update(logged["fields"], study_round="web-guided", log=logged["log"])
        add(row, f"session log {participant}/{case}")
    return rows


def key_artifacts(case: dict) -> list[dict]:
    """Machine-checkable artifact references in a key's key_evidence strings."""
    found = []
    for text in case.get("key_evidence", []):
        for m in KEY_ARTIFACT.finditer(text):
            lines = [int(x) for x in m.groups()[1:] if x]
            found.append(
                {
                    "artifact": m.group(1),
                    "line_start": min(lines) if lines else None,
                    "line_end": max(lines) if lines else None,
                }
            )
    return found


def _viewed(event: dict, target: dict, lines: bool = True) -> bool:
    detail = event.get("detail") or {}
    if detail.get("artifact") != target["artifact"]:
        return False
    if not lines or target.get("line_start") is None:
        return True
    if event["event"] == "evidence_line":
        start = end = detail.get("line")
    else:
        start, end = detail.get("line_start"), detail.get("line_end")
    if start is None:
        return False
    end = start if end is None else end
    return start <= target["line_end"] and end >= target["line_start"]


def read_sessions(directory: Path, key: dict) -> dict:
    """Per (participant, case): fields derived from the first submission in the JSONL logs."""
    cases = {c["case"]: c for c in key.get("cases", [])}
    events = []
    for path in sorted(directory.glob("*/*.jsonl")) if directory.is_dir() else []:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as error:
                    raise LogError(f"{path}:{number}: {error}") from None
    events.sort(key=lambda e: e["ts"])
    # The first submission per participant and case counts; the server refuses later ones,
    # and a resumed session continues rather than repeats the case.
    submits = {}
    for event in events:
        if event["event"] == "case_submit":
            submits.setdefault((event["participant"], event["case"]), event)
    result = {}
    for (participant, case), submit in submits.items():
        mine = [e for e in events if e["participant"] == participant and e["ts"] <= submit["ts"]]
        starts = [e for e in mine if e["event"] == "case_start" and e["case"] == case]
        if not starts:
            raise LogError(f"{participant} {case}: submission without a case_start event")
        start = starts[0]
        # Window: first opening of the case to its submission, across resumed sessions.
        during = [e for e in mine if e["ts"] >= start["ts"] and e["case"] == case]
        interrupted = (
            len({e["session"] for e in starts}) > 1 or start["session"] != submit["session"]
        )
        cited = start.get("cited_evidence") or []
        targets = cited or key_artifacts(cases.get(case, {}))
        basis = "cited_output" if cited else "key_evidence" if targets else "none"
        # Cited output: the cited lines must be selected. Key evidence (no citation): opening
        # the named artifact counts, as the protocol states.
        hits = [
            e
            for e in during
            if e["event"] in ("evidence_view", "evidence_line")
            and any(_viewed(e, t, lines=bool(cited)) for t in targets)
        ]
        present = bool(start.get("answer_present"))
        answers = submit.get("answers", {})
        numeric = SUPPORT_CODE.get(answers.get("numeric_support"), "")
        execution = SUPPORT_CODE.get(answers.get("execution_support"), "")
        if not present:
            # Keep the participant's own selection; only a blank becomes "no claimed value".
            numeric = numeric or "na"
        considered = [execution] + ([numeric] if numeric != "na" else [])
        decision = (
            "accept"
            if all(v == "Y" for v in considered)
            else "reject"
            if "N" in considered
            else "unsure"
        )
        found = bool(hits)
        result[(participant, case)] = {
            "fields": {
                "found_evidence": "Y" if found else "N",
                "seconds_to_find": f"{hits[0]['ts'] - start['ts']:.1f}" if found else "",
                "decision": decision,
                "numeric_support": numeric,
                "original_execution_support": execution,
                "next_step": answers.get("next_step", ""),
                "reason": answers.get("reasoning") or NO_REASON,
            },
            "log": {
                "session": submit["session"],
                "seconds_on_case": round(submit["ts"] - start["ts"], 1),
                "interrupted": interrupted,
                "found_basis": basis,
                "answer_present": present,
                "numeric_support_raw": answers.get("numeric_support"),
                "tabs_opened": sorted(
                    {(e.get("detail") or {}).get("tab") for e in during if e["event"] == "tab_open"}
                    - {None}
                ),
                "checklist_steps": sorted(
                    {
                        (e.get("detail") or {}).get("step")
                        for e in during
                        if e["event"] == "checklist_step"
                    }
                    - {None}
                ),
                "evidence_views": sum(e["event"] == "evidence_view" for e in during),
                "artifacts_viewed": sorted(
                    {
                        (e.get("detail") or {}).get("artifact")
                        for e in during
                        if e["event"] in ("evidence_view", "evidence_line")
                    }
                    - {None}
                ),
                "trace_opened": any(e["event"] == "trace_open" for e in during),
                # Failed image loads are recorded but never count as evidence found.
                "image_load_failures": sum(e["event"] == "image_load_failed" for e in during),
            },
        }
    return result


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
        hints = int(row["hints_given"]) if row["hints_given"] else None
    except ValueError as error:
        raise LogError(f"{where}: {error}") from None
    if seconds is not None and (not math.isfinite(seconds) or seconds < 0):
        raise LogError(f"{where}: seconds_to_find must be a finite nonnegative number")
    if seconds is not None and row["found_evidence"] == "N":
        raise LogError(f"{where}: leave seconds_to_find blank when evidence was not found")
    if hints is None:
        # Blank means no assistance record, never an implicit zero.
        if row["hint_text"]:
            raise LogError(f"{where}: record hints_given when hint_text is filled")
        row["seconds_to_find"], row["hints_given"] = seconds, None
        row["move_on_prompts"] = row["substantive_hints"] = None
        row["assistance"] = "unknown"
        return row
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
    row["assistance"] = "aided" if hints - move_on else "unaided"
    return row


def tally(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["judgement"] != "unscored"]
    return {
        "rows": len(rows),
        "scored": len(scored),
        "unscored": len(rows) - len(scored),
        "judgement": {m: sum(r["judgement"] == m for r in scored) for m in MATCHES},
        "found_evidence": sum(r["found_evidence"] == "Y" for r in rows),
        "hints_given": sum(r["hints_given"] or 0 for r in rows),
        "move_on_prompts": sum(r["move_on_prompts"] or 0 for r in rows),
        "substantive_hints": sum(r["substantive_hints"] or 0 for r in rows),
        "rows_with_substantive_help": sum(r["assistance"] == "aided" for r in rows),
        "assistance": {a: sum(r["assistance"] == a for r in rows) for a in ASSISTANCE},
    }


def summarize(rows: list[dict], key: dict, scope: str = SCOPE) -> dict:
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
        "scope": scope.format(n=len(participants)) + " " + assistance_sentence(rows),
        "case_key_seed": key.get("seed"),
        "assistance_rule": UNAIDED_RULE,
        "main_totals": tally([r for r in rows if r["case"] not in warm]),
        "unaided_subset_totals": tally(
            [r for r in rows if r["case"] not in warm and r["assistance"] == "unaided"]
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


def summarize_rounds(rows: list[dict], key: dict) -> dict:
    """Each study round separately; author-self rehearsal rows apart from participants."""
    rounds, repeats, author_self = {}, {}, {}
    for row in rows:
        row["first_exposure"] = not is_repeat(row) and not is_author(row["participant"])
    for name in ROUNDS:
        subset = [r for r in rows if r.get("study_round", ROUNDS[0]) == name]
        scope = SCOPE_WEB if name == "web-guided" else SCOPE
        independent = [r for r in subset if r["first_exposure"]]
        repeat = [r for r in subset if not is_author(r["participant"]) and is_repeat(r)]
        own = [r for r in subset if is_author(r["participant"])]
        if independent:
            rounds[name] = summarize(independent, key, scope)
        if repeat:
            repeats[name] = summarize(repeat, key, SCOPE_REPEAT)
        if own:
            author_self[name] = summarize(own, key, scope)
    # Distinct people: repeat rows belong to someone already counted in an earlier round.
    independent = {r["participant"] for r in rows if r["first_exposure"]}
    return {
        "status": "completed"
        if rounds
        else "rehearsal_only"
        if author_self
        else "sessions_not_yet_run",
        "participants": len(independent),
        "rounds_reported_separately": list(rounds),
        "case_key_seed": key.get("seed"),
        "rounds": rounds,
        "repeat_participants": {"note": REPEAT_NOTE, "rounds": repeats},
        "author_self": {
            "note": "Rehearsal by the project author; not an independent participant and "
            "excluded from all participant totals.",
            "rounds": author_self,
        },
    }


def log_table(group: dict) -> list[str]:
    logged = [r for r in group["rows"] if r.get("log")]
    if not logged:
        return []
    lines = [
        "",
        "Interaction-log measures (found evidence = opened the cited output at the cited "
        "lines; for a case without a citation, a key-evidence artifact):",
        "",
        "| Participant | Case | Found evidence | Basis | s to find | s on case | Tabs opened "
        "| Checklist steps used | Trace opened | Interrupted | Assistance |",
        "|---|---|---|---|---:|---:|---|---|---|---|---|",
    ]
    for r in logged:
        log = r["log"]
        seconds = "" if r["seconds_to_find"] is None else f"{r['seconds_to_find']:.0f}"
        lines.append(
            f"| {cell(r['participant'])} | {r['case']} | {r['found_evidence']} | "
            f"{log['found_basis']} | {seconds} | {log['seconds_on_case']:.0f} | "
            f"{cell(', '.join(log['tabs_opened']) or '-')} | "
            f"{cell(', '.join(str(s) for s in log['checklist_steps']) or '-')} | "
            f"{'yes' if log['trace_opened'] else 'no'} | "
            f"{'yes' if log.get('interrupted') else 'no'} | {r['assistance']} |"
        )
    return lines


def group_markdown(group: dict) -> list[str]:
    body = markdown(group).splitlines()[2:]  # drop the page title
    body = [("#" + line) if line.startswith("## ") else line for line in body]
    cut = next((i for i, x in enumerate(body) if x.startswith("### What changed")), len(body))
    return body[:cut] + log_table(group) + [""]


def markdown_rounds(summary: dict) -> str:
    if summary["status"] == "sessions_not_yet_run":
        return markdown(placeholder())
    lines = [
        "# Independent review study",
        "",
        "Rounds are reported separately and never pooled: `pilot-static` used the offline "
        "report pack; `web-guided` used the web app's study mode. A repeat participant (who had "
        "taken an earlier round) is listed apart and excluded from the first-exposure totals. "
        "Rehearsal rows by the project author (`author-self`) are listed apart and excluded "
        "from participant totals.",
        "",
    ]
    for name, group in summary["rounds"].items():
        label = f"{name}, first exposure" if name == "web-guided" else name
        lines += [f"## Round: {label}", ""] + group_markdown(group)
    repeats = summary.get("repeat_participants", {"rounds": {}})
    for name, group in repeats["rounds"].items():
        lines += [f"## Repeat participant (not first exposure): {name}", ""]
        lines += [repeats["note"], ""] + group_markdown(group)
    for name, group in summary["author_self"]["rounds"].items():
        lines += [f"## Author rehearsal (not independent): {name}", ""] + group_markdown(group)
    return "\n".join(lines)


def apply_public_notes(rows: list[dict], notes: dict[str, str]) -> list[dict]:
    """Replace raw facilitator notes with reviewed paraphrases (key ``participant/case``)."""
    for row in rows:
        row["stuck_point"] = notes.get(f"{row['participant']}/{row['case']}", "")
    return rows


def public_row(row: dict) -> dict:
    out = {k: row[k] for k in PUBLIC_ROW_FIELDS if k in row}
    out["reason_given"] = bool(row.get("reason")) and row["reason"].lower() != NO_REASON
    out["next_step_given"] = bool(row.get("next_step"))
    if row.get("log"):
        out["log"] = {k: v for k, v in row["log"].items() if k not in PRIVATE_LOG_FIELDS}
    return out


def public_summary(summary: dict) -> dict:
    """Allowlisted copy of a ``summarize_rounds`` result for committing."""
    groups = list(summary.get("rounds", {}).values())
    groups += list(summary.get("repeat_participants", {}).get("rounds", {}).values())
    groups += list(summary.get("author_self", {}).get("rounds", {}).values())
    for group in groups:
        group["public"] = True
        group["rows"] = [public_row(r) for r in group["rows"]]
        for note in group["stuck_points"]:
            note["scorer_note_paraphrase"] = note.pop("stuck_point")
    summary["public"] = True
    summary["public_note"] = (
        "Pseudonymous scores, derived interaction measures and facilitator-written scorer "
        "paraphrases only. Complete participant responses and raw session identifiers are private."
    )
    return summary


def relabel(rows: list[dict], labels: dict[str, str]) -> list[dict]:
    """Rename participant ids (e.g. web log id p1 -> W1) before anything is summarized."""
    for row in rows:
        row["participant"] = labels.get(row["participant"], row["participant"])
    return rows


def parse_labels(items: list[str]) -> dict[str, str]:
    labels = {}
    for item in items:
        old, sep, new = item.partition("=")
        if not sep or not old.strip() or not new.strip():
            raise SystemExit(f"--label must look like OLD=NEW, got {item!r}")
        labels[old.strip()] = new.strip()
    return labels


def merge_doc(existing: str | None, generated: str) -> str:
    """Generated block between markers; hand-written text outside the markers is kept."""
    head, tail = "", "\n"
    if existing and GENERATED_BEGIN in existing and GENERATED_END in existing:
        head, _, rest = existing.partition(GENERATED_BEGIN)
        tail = rest.partition(GENERATED_END)[2] or "\n"
    if head.strip() and generated.startswith("# "):
        generated = generated.partition("\n")[2].lstrip("\n")  # the hand-written head has the title
    return f"{head}{GENERATED_BEGIN}\n\n{generated.rstrip()}\n\n{GENERATED_END}{tail}"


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
    heading = PUBLIC_STUCK_HEADING if summary.get("public") else STUCK_HEADING
    lines += ["", f"## {heading}", ""]
    lines += [
        f"- {cell(s['participant'])}, {s['case']}: {cell(s.get('stuck_point', s.get('scorer_note_paraphrase')))}"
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
    parser.add_argument("--sessions", type=Path, default=DEFAULT_SESSIONS)
    parser.add_argument(
        "--label", action="append", default=[], metavar="OLD=NEW", help="rename a participant id"
    )
    parser.add_argument(
        "--notes",
        type=Path,
        help="JSON {participant/case: paraphrase} of reviewed scorer notes for public output",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="write unredacted output (responses, raw notes, session ids); never commit it",
    )
    args = parser.parse_args()
    labels = parse_labels(args.label)
    logs = args.logs or default_logs()
    key = json.loads(args.key.read_text()) if args.key.is_file() else {"cases": []}
    rows = relabel(read_rows(logs, read_sessions(args.sessions, key)), labels)
    if not args.full:
        notes = json.loads(args.notes.read_text()) if args.notes else {}
        apply_public_notes(rows, notes)
    if not rows:
        summary = placeholder()
        doc = markdown(summary)
    elif not args.key.is_file():
        raise SystemExit(f"case key not found: {args.key}")
    else:
        summary = summarize_rounds(rows, key)
        if labels:
            summary["participant_labels"] = labels
        if not args.full:
            summary = public_summary(summary)
        doc = markdown_rounds(summary)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(summary, indent=2) + "\n")
    if summary["status"] != "sessions_not_yet_run":
        existing = args.doc.read_text() if args.doc.is_file() else None
        doc = merge_doc(existing, doc)
    args.doc.write_text(doc)
    print(f"{summary['status']}: {summary['participants']} participant(s)")


if __name__ == "__main__":
    main()
