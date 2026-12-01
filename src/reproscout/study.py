"""Guided review-study mode for the loopback workspace (``reproscout serve --study DIR``).

The study workspace is built by ``scripts/build_review_study_workspace.py``. In study mode the
server shows only the study cases, removes the reference scorer's correctness from every
response, adds a factual status strip that has the same fields for every case, and appends
participant interaction events to a local JSONL log under a gitignored ``private/`` directory.
Nothing is sent anywhere else.
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path

# Keys whose values come from the reference-answer scorer (or restate it). Removed at any
# depth from every study-mode response. "outcome" is a controller summary that, for
# historical runs without an execution ledger, would read "failed"; the status strip states
# the underlying facts instead.
SCORER_KEYS = frozenset(
    {
        "evaluation",
        "correct",
        "question_correct",
        "correct_questions",
        "total_questions",
        "solved",
        "answer_solved",
        "answer_solved_with_verified_execution",
        "scorer",
        "references_path",
        "answers_path",
        "reference_path",
    }
)
HIDDEN_KEYS = SCORER_KEYS | {"scoring", "outcome"}

PARTICIPANT = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,39}")
SESSION = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}")
SUPPORT = ("supported", "not_supported", "uncertain")
# Part (a) also offers a neutral choice for reports that claim no value; same for every case.
NUMERIC_SUPPORT = (*SUPPORT, "no_claimed_value")
LESSON_MARKER = "Frozen development lessons:"
LESSON_END = "\nPublic answer type contracts"
LESSON_NOTE = "[Loaded lessons are not shown in study mode.]"
EVENTS = frozenset(
    {
        "start_page",
        "session_start",
        "case_start",
        "tab_open",
        "panel_open",
        "checklist_step",
        "evidence_view",
        "evidence_line",
        "image_load_failed",
        "trace_open",
        "trace_message_open",
        "finish",
    }
)
MAX_TEXT = 5000


def redact(value, hidden=HIDDEN_KEYS):
    """Copy of ``value`` without hidden keys at any depth."""
    if isinstance(value, dict):
        return {k: redact(v, hidden) for k, v in value.items() if k not in hidden}
    if isinstance(value, list):
        return [redact(v, hidden) for v in value]
    return value


def hidden_paths(value, hidden=HIDDEN_KEYS, path=""):
    """Paths of hidden keys still present (verification and tests)."""
    found = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k in hidden:
                found.append(f"{path}/{k}")
            found += hidden_paths(v, hidden, f"{path}/{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            found += hidden_paths(v, hidden, f"{path}[{i}]")
    return found


def strip_lessons(value, contents=()):
    """Remove loaded-lesson text from trace strings at any depth (study mode hides lessons).

    Condition-B and constrained runs append lessons after a fixed marker, up to the public
    answer-type contracts; product runs append approved lesson snapshots verbatim.
    """
    if isinstance(value, dict):
        return {k: strip_lessons(v, contents) for k, v in value.items()}
    if isinstance(value, list):
        return [strip_lessons(v, contents) for v in value]
    if not isinstance(value, str):
        return value
    start = value.find(LESSON_MARKER)
    if start >= 0:
        end = value.find(LESSON_END, start)
        value = value[:start] + LESSON_NOTE + ("\n" + value[end:] if end >= 0 else "")
    for text in contents:
        if isinstance(text, str) and text.strip():
            value = value.replace(text, LESSON_NOTE)
    return value


def status_strip(details: dict, question_id: str) -> dict:
    """Facts only, with the same fields and value types for every case."""
    question = details.get("assessment", {}).get("questions", {}).get(question_id, {})
    candidate = question.get("candidate") or {}
    present = candidate.get("value") is not None
    terminal = [
        e
        for e in details.get("ledger", [])
        if e.get("operation") == "execute_author"
        and e.get("status") in ("succeeded", "failed", "failed_or_timeout")
    ]
    succeeded = sum(e["status"] == "succeeded" for e in terminal)
    failed = len(terminal) - succeeded
    execution = (
        "not_recorded"
        if not terminal
        else "succeeded"
        if not failed
        else "failed"
        if not succeeded
        else "mixed"
    )
    audit = details.get("source_audit") or {}
    unchanged = audit.get("unchanged")
    changed = audit.get("changed_or_missing")
    return {
        "answer": {
            "state": "present" if present else "absent",
            "cited_outputs": len(candidate.get("evidence") or []) if present else 0,
        },
        "original_execution": {"state": execution, "succeeded": succeeded, "failed": failed},
        "author_inputs": {
            "state": "unchanged"
            if unchanged is True
            else "changed"
            if unchanged is False
            else "not_audited",
            "checked": audit.get("checked_files") if unchanged is not None else None,
            "changed": len(changed or []) if unchanged is not None else None,
        },
        "blocker": {"state": "present" if details.get("blocker") else "absent"},
    }


def _scalar_detail(detail) -> dict:
    """Event details are small flat dicts of strings, numbers, booleans, or null."""
    if detail is None:
        return {}
    if not isinstance(detail, dict) or len(detail) > 12:
        raise ValueError("Event detail must be a small object")
    clean = {}
    for key, value in detail.items():
        if not isinstance(key, str) or not re.fullmatch(r"[a-z_]{1,40}", key):
            raise ValueError("Invalid event detail key")
        if isinstance(value, str):
            value = value[:500]
        elif value is not None and not isinstance(value, (bool, int, float)):
            raise ValueError("Event detail values must be scalars")
        clean[key] = value
    return clean


class StudyLog:
    """Append-only participant interaction log under a gitignored private/ directory."""

    def __init__(self, directory: Path, repo_root: Path):
        directory, private = directory.resolve(), (repo_root / "private").resolve()
        if not directory.is_relative_to(private):
            raise ValueError(f"Study log directory must be inside {private} (gitignored)")
        self.directory = directory
        self.lock = threading.Lock()
        self.sessions: dict[str, str] = {}

    def path(self, participant: str, session: str) -> Path:
        return self.directory / participant / f"{session}.jsonl"

    def records(self, participant: str) -> list[dict]:
        """Every logged record for one participant, across sessions, in time order."""
        result = []
        for path in sorted((self.directory / participant).glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    result.append(json.loads(line))
        return sorted(result, key=lambda r: r["ts"])

    def submitted(self, participant: str) -> list[str]:
        seen = []
        for record in self.records(participant):
            if record["event"] == "case_submit" and record["case"] not in seen:
                seen.append(record["case"])
        return seen

    def start(self, participant) -> dict:
        """New session; a returning participant resumes after their recorded submissions."""
        if not isinstance(participant, str) or not PARTICIPANT.fullmatch(participant):
            raise ValueError("Participant ID: letters, digits and '-', for example P2")
        with self.lock:
            previous = sorted(p.stem for p in (self.directory / participant).glob("*.jsonl"))
        completed = self.submitted(participant)
        session = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + uuid.uuid4().hex[:8]
        with self.lock:
            self.sessions[session] = participant
        self.append(session, "session_start", {})
        if previous:
            self.append(
                session,
                "session_resume",
                {"previous_sessions": len(previous), "completed_cases": len(completed)},
                extra={"previous_session": previous[-1], "completed": completed},
            )
        return {
            "participant": participant,
            "session": session,
            "resumed": bool(previous),
            "completed": completed,
        }

    def participant(self, session) -> str:
        if not isinstance(session, str) or not SESSION.fullmatch(session):
            raise ValueError("Unknown study session; start again from the start page")
        with self.lock:
            if session in self.sessions:
                return self.sessions[session]
        # Resume after a server restart: the session file already exists.
        for path in self.directory.glob(f"*/{session}.jsonl"):
            if PARTICIPANT.fullmatch(path.parent.name):
                with self.lock:
                    self.sessions[session] = path.parent.name
                return path.parent.name
        raise ValueError("Unknown study session; start again from the start page")

    def append(self, session, event, detail, case=None, extra=None) -> dict:
        participant = self.participant(session)
        record = {
            "ts": round(time.time(), 3),
            "participant": participant,
            "session": session,
            "event": event,
            "case": case,
            "detail": detail,
            **(extra or {}),
        }
        path = self.path(participant, session)
        with self.lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
        return record


class StudyMode:
    """Study case list, sanitized details, and logging for one study workspace."""

    def __init__(self, workspace, log: StudyLog):
        self.workspace = workspace
        self.log = log
        spec = json.loads((workspace.root / "study.json").read_text())
        self.cases = [
            {
                "case": c["case"],
                "label": c["label"],
                "run_id": c["run_id"],
                "question_id": c["question_id"],
                "warmup": bool(c.get("warmup")),
                "optional": bool(c.get("optional")),
            }
            for c in spec["cases"]
        ]
        self.by_run = {c["run_id"]: c for c in self.cases}
        self.by_case = {c["case"]: c for c in self.cases}
        for case in self.cases:
            workspace.source(case["run_id"])  # every case must resolve to a retained run

    def case_for_run(self, key) -> dict:
        case = self.by_run.get(key)
        if not case:
            raise ValueError("Not a study case")
        return case

    def details(self, key) -> dict:
        case = self.case_for_run(key)
        raw = self.workspace.base_details(key)
        qid = case["question_id"]
        assessment = raw.get("assessment", {})
        question = assessment.get("questions", {}).get(qid, {})
        candidate = question.get("candidate") or {}
        status = status_strip(raw, qid)
        manifest = dict(raw.get("manifest", {}))
        manifest["questions"] = {qid: manifest.get("questions", {}).get(qid, "")}
        manifest["answer_types"] = {qid: (manifest.get("answer_types") or {}).get(qid)}
        sanitized = {
            **raw,
            "manifest": manifest,
            "assessment": {**assessment, "questions": {qid: question}},
            "reviews": [],
            "lessons": [],
            "run": {
                k: raw["run"].get(k)
                for k in ("id", "title", "task_id", "language", "status", "historical")
            },
            "study": {
                **case,
                "question": manifest["questions"][qid],
                "claimed_value": candidate.get("value"),
                "cited_evidence": candidate.get("evidence") or [],
                "status": status,
            },
        }
        return redact(sanitized)

    def runs(self) -> list[dict]:
        return [
            {
                "id": c["run_id"],
                "title": c["label"],
                "task_id": "",
                "language": "",
                "status": "finished",
                "questions": 1,
                "reviewed": 0,
                "historical": False,
                "study_case": c["case"],
            }
            for c in self.cases
        ]

    def public(self) -> dict:
        return {"enabled": True, "cases": self.cases}

    def event(self, data) -> dict:
        event = data.get("event")
        if event not in EVENTS:
            raise ValueError("Unknown study event")
        case = data.get("case")
        if case is not None and case not in self.by_case:
            raise ValueError("Unknown study case")
        detail = _scalar_detail(data.get("detail"))
        extra = None
        if event == "case_start" and case:
            # Record what the case cites so the summarizer can tell whether it was opened.
            study = self.details(self.by_case[case]["run_id"])["study"]
            extra = {
                "question_id": study["question_id"],
                "answer_present": study["status"]["answer"]["state"] == "present",
                "cited_evidence": study["cited_evidence"],
            }
        self.log.append(data.get("session"), event, detail, case, extra)
        return {"logged": True}

    def decision(self, data) -> dict:
        case = data.get("case")
        if case not in self.by_case:
            raise ValueError("Unknown study case")
        participant = self.log.participant(data.get("session"))
        if case in self.log.submitted(participant):
            # First submissions are kept; a resumed session cannot overwrite them.
            raise ValueError("This case is already recorded for this participant")
        answers = {}
        if data.get("numeric_support") not in NUMERIC_SUPPORT:
            raise ValueError("Choose an answer for question (a)")
        if data.get("execution_support") not in SUPPORT:
            raise ValueError("Choose Supported, Not supported, or Uncertain for question (b)")
        for field in ("numeric_support", "execution_support"):
            answers[field] = data[field]
        reasoning = data.get("reasoning")
        if not isinstance(reasoning, str) or not reasoning.strip():
            raise ValueError("Reasoning is required")
        next_step = data.get("next_step") or ""
        if not isinstance(next_step, str):
            raise ValueError("Next step must be text")
        answers["reasoning"] = reasoning.strip()[:MAX_TEXT]
        answers["next_step"] = next_step.strip()[:MAX_TEXT]
        self.log.append(data.get("session"), "case_submit", {}, case, {"answers": answers})
        index = [c["case"] for c in self.cases].index(case)
        following = self.cases[index + 1]["case"] if index + 1 < len(self.cases) else None
        return {"saved": True, "next_case": following}
