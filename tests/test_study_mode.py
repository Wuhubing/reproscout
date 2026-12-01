"""Guided review-study mode: study workspace, sanitized API, status strip, local log, summarizer.

All fixtures are synthetic (tests/study_fixture.py). The real case specification and key are
private; when the facilitator's private key is present, the audit test also checks that none of
its phrases appear in committed files.
"""

import csv
import hashlib
import importlib.util
import json
import re
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from study_fixture import KEY, LESSON_BODY, RUNS, SNAPSHOT_BODY, make_root

from reproscout.study import HIDDEN_KEYS, LESSON_MARKER, SCORER_KEYS, StudyLog, hidden_paths
from reproscout.web import Workspace, handler, study_workspace

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_KEY = ROOT / "private/review-study/case-key.json"
# Retained-run identifiers look like <UTC timestamp with microseconds>Z-<task>-run-<arm>.
RUN_ID = re.compile(r"\d{8}T\d{12}Z-")


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load("build_review_study_workspace")
summary = load("summarize_review_study")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def study(tmp_path_factory):
    base = tmp_path_factory.mktemp("studyroot")
    spec = make_root(base)
    before = {k: digest(base / v[0] / "report.html") for k, v in RUNS.items()}
    result = builder.build(base, spec, base / "private/review-study/workspace")
    after = {k: digest(base / v[0] / "report.html") for k, v in RUNS.items()}
    assert before == after, "original reports must stay untouched"
    workspace = study_workspace(base, Path("private/review-study/workspace"))
    return base, workspace, result


@pytest.fixture()
def server(study):
    _, workspace, _ = study
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler(workspace))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}", httpd.server_port, workspace
    finally:
        httpd.shutdown()
        httpd.server_close()


def get(url):
    return json.load(urllib.request.urlopen(url))


def post(base, port, path, data, token):
    request = urllib.request.Request(
        base + path,
        data=json.dumps(data).encode(),
        headers={
            "Content-Type": "application/json",
            "X-ReproScout-CSRF": token,
            "Origin": f"http://127.0.0.1:{port}",
        },
    )
    return json.load(urllib.request.urlopen(request))


# Study workspace ------------------------------------------------------------------------


def test_cases_are_neutral_ordered_and_sanitized(study):
    base, _, result = study
    cases = result["cases"]
    assert [c["label"] for c in cases] == ["Case 1", "Case 2", "Case 3", "Case 4"]
    assert [c["run_id"] for c in cases] == ["case-1", "case-2", "case-3", "case-4"]
    assert cases[0]["warmup"] and cases[-1]["optional"]
    runs = base / "private/review-study/workspace/reports/workspace-runs"
    for case in cases:
        run = runs / case["run_id"]
        for name in ("manual-review.json", "review-history.json", "retry-context.json"):
            assert not (run / name).exists()
        assert not (run / "lessons.md").exists()
        assessment = json.loads((run / "review-assessment.json").read_text())
        assert assessment["manual_review"] is None and assessment["review_history"] == []
        assert all(q["correct"] is None for q in assessment["questions"].values())
        assert assessment["scoring"] == "Not scored"
        for name in ("summary.json", "diagnosis.json", "fidelity-assessment.json"):
            if (run / name).exists():
                assert not hidden_paths(json.loads((run / name).read_text()), SCORER_KEYS)
        assert '"solved"' not in (run / "diagnosis.json").read_text()
    public = json.loads((base / "private/review-study/workspace/study.json").read_text())
    assert "SYNTHETIC-SECRET" not in json.dumps(public) and "source" not in json.dumps(public)


def test_study_workspace_must_be_private(tmp_path):
    spec = make_root(tmp_path)
    with pytest.raises(builder.StudyBuildError, match="gitignored"):
        builder.build(tmp_path, spec, tmp_path / "public-workspace")


def test_loaded_lessons_are_removed_from_workspace_and_trace(study, server):
    base, _, result = study
    runs = base / "private/review-study/workspace/reports/workspace-runs"
    for case in result["cases"]:
        run = runs / case["run_id"]
        text = (run / "trajectory.json").read_text()
        assert LESSON_MARKER not in text and LESSON_BODY not in text and SNAPSHOT_BODY not in text
        if (run / "lessons-snapshot.json").exists():
            assert json.loads((run / "lessons-snapshot.json").read_text()) == []
    # Contracts and other trace content are kept.
    assert "Public answer type contracts" in (runs / "case-2/trajectory.json").read_text()
    # The serve-time filter strips lessons even from a trace that still contains them.
    url, _, workspace = server
    trajectory = runs / "case-2/trajectory.json"
    original = trajectory.read_text()
    try:
        raw = json.loads(original)
        raw["messages"][0]["content"] += "\nFrozen development lessons:\n" + LESSON_BODY
        trajectory.write_text(json.dumps(raw))
        trace = json.dumps(get(url + "/api/runs/case-2/trace"))
        assert LESSON_BODY not in trace and LESSON_MARKER not in trace
        assert "Synthetic task prompt." in trace
    finally:
        trajectory.write_text(original)


# Study-mode API ---------------------------------------------------------------------------


def test_api_hides_correctness_everywhere(server):
    base, port, workspace = server
    boot = get(base + "/api/bootstrap")
    assert boot["study"]["enabled"] and boot["projects"] == [] and boot["lessons"] == []
    payloads = [boot, get(base + "/api/runs")]
    for case in boot["study"]["cases"]:
        details = get(base + f"/api/runs/{case['run_id']}")
        payloads += [details, get(base + f"/api/runs/{case['run_id']}/trace")]
        # Only the study question is shown; other questions' answers stay out of view.
        assert list(details["manifest"]["questions"]) == [case["question_id"]]
        assert list(details["assessment"]["questions"]) == [case["question_id"]]
        assert details["reviews"] == [] and details["lessons"] == []
    for payload in payloads:
        assert not hidden_paths(payload), hidden_paths(payload)[:3]
        text = json.dumps(payload)
        assert '"scoring"' not in text and "Not scored" not in text
        assert '"solved"' not in text and '"question_correct"' not in text
    for path in ("/api/runs/case-1/export", "/archive/anything.html"):
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(base + path)
        assert error.value.code == 404
    with pytest.raises(urllib.error.HTTPError) as error:
        get(base + "/api/runs/syn-ok-run")
    assert error.value.code == 400


def test_study_mode_refuses_every_other_mutation(server):
    base, port, workspace = server
    for path in ("/api/runs", "/api/projects", "/api/runs/case-1/review", "/api/lessons"):
        with pytest.raises(urllib.error.HTTPError) as error:
            post(base, port, path, {"x": 1}, workspace.token)
        assert error.value.code == 403
    # The loopback Host / Origin / CSRF protections still apply to study endpoints.
    with pytest.raises(urllib.error.HTTPError) as error:
        post(base, port, "/api/study/session", {"participant": "P9"}, "wrong-token")
    assert error.value.code == 403
    request = urllib.request.Request(base + "/api/bootstrap", headers={"Host": "evil.invalid"})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)
    assert error.value.code == 403


def test_status_strip_has_identical_shape_for_every_case(study):
    _, workspace, result = study

    def shape(value):
        if isinstance(value, dict):
            return {k: shape(v) for k, v in value.items()}
        return "number-or-null" if value is None or isinstance(value, int) else type(value).__name__

    strips = {c["case"]: workspace.details(c["run_id"])["study"]["status"] for c in result["cases"]}
    assert len({json.dumps(shape(s), sort_keys=True) for s in strips.values()}) == 1
    assert set(strips["case-1"]) == {"answer", "original_execution", "author_inputs", "blocker"}
    assert strips["case-1"]["original_execution"]["state"] == "succeeded"
    assert strips["case-1"]["author_inputs"] == {"state": "unchanged", "checked": 3, "changed": 0}
    historical, blocked, figure = strips["case-2"], strips["case-3"], strips["case-4"]
    assert historical["original_execution"]["state"] == "not_recorded"
    assert historical["author_inputs"] == {"state": "changed", "checked": 6, "changed": 1}
    assert blocked["answer"]["state"] == "absent" and blocked["blocker"]["state"] == "present"
    assert blocked["original_execution"] == {"state": "mixed", "succeeded": 1, "failed": 1}
    assert figure["answer"] == {"state": "present", "cited_outputs": 1}


def test_frontend_study_components_do_not_render_scorer_fields():
    source = (ROOT / "frontend/src/main.tsx").read_text()
    study = source[source.index("type StudyContext") : source.index("function Lessons(")]
    for term in ("scoring", "correct", "evaluation", "solved", "outcome"):
        assert term not in study.lower(), term
    assert '{!study && (<>\n      <div className="page-heading">' in source  # score row hidden


# Answer-key content ------------------------------------------------------------------------


def test_no_answer_key_content_in_committed_files_or_bundle():
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    assert not any(p.startswith("private/") or "case-key" in p for p in tracked)
    bundle = sorted((ROOT / "src/reproscout/static/assets").glob("*.js"))
    assert bundle
    checked = [
        *bundle,
        ROOT / "src/reproscout/study.py",
        ROOT / "scripts/build_review_study_workspace.py",
        ROOT / "deliverables/review-study/protocol-template.md",
        ROOT / "deliverables/review-study/session-log-template.csv",
        Path(__file__),
        ROOT / "tests/study_fixture.py",
        ROOT / "tests/test_study_mode_browser.py",
    ]
    private_phrases = []
    if PRIVATE_KEY.is_file():
        for case in json.loads(PRIVATE_KEY.read_text())["cases"]:
            private_phrases += [case["answer"][:40], case["rubric"][:40], case["source_dir"]]
            private_phrases += [e[:30] for e in case.get("key_evidence", [])]
    for path in checked:
        text = path.read_text(errors="replace")
        assert not RUN_ID.search(text), f"{path}: retained-run identifier"
        for phrase in private_phrases:
            assert phrase not in text, f"{path}: private key phrase {phrase[:12]!r}"


# Interaction log ---------------------------------------------------------------------------


def test_log_directory_must_be_under_gitignored_private(tmp_path):
    with pytest.raises(ValueError, match="private"):
        StudyLog(tmp_path / "sessions", tmp_path)
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", "private/review-study/sessions/P2/x.jsonl"], cwd=ROOT
    )
    assert ignored.returncode == 0


def decision(session, case, **fields):
    return {
        "session": session,
        "case": case,
        "numeric_support": "supported",
        "execution_support": "uncertain",
        "reasoning": "line two shows it",
        "next_step": "",
        **fields,
    }


def test_events_and_decisions_append_only_to_private_log(server, study):
    root, _, _ = study
    base, port, workspace = server
    token = workspace.token
    with pytest.raises(urllib.error.HTTPError):
        post(base, port, "/api/study/session", {"participant": "../etc"}, token)
    session = post(base, port, "/api/study/session", {"participant": "P9"}, token)["session"]
    event = {"session": session, "case": "case-1"}
    post(base, port, "/api/study/event", {**event, "event": "case_start"}, token)
    detail = {"artifact": "artifacts/step-001.stdout.txt", "line_start": 2, "line_end": 2}
    post(
        base, port, "/api/study/event", {**event, "event": "evidence_view", "detail": detail}, token
    )
    for bad in ({"event": "send_somewhere"}, {"event": "tab_open", "detail": {"x": [1]}}):
        with pytest.raises(urllib.error.HTTPError):
            post(base, port, "/api/study/event", {"session": session, **bad}, token)
    with pytest.raises(urllib.error.HTTPError):
        post(base, port, "/api/study/decision", decision(session, "case-1", reasoning=" "), token)
    with pytest.raises(urllib.error.HTTPError):  # "not applicable" is only for part (a)
        post(
            base,
            port,
            "/api/study/decision",
            decision(session, "case-1", execution_support="no_claimed_value"),
            token,
        )
    saved = post(base, port, "/api/study/decision", decision(session, "case-1"), token)
    assert saved == {"saved": True, "next_case": "case-2"}
    workspace_files = root / "private/review-study/workspace"
    logs = [p for p in root.rglob("*.jsonl") if not p.is_relative_to(workspace_files)]
    assert logs and all(p.is_relative_to(root / "private/review-study/sessions/P9") for p in logs)
    assert not list(workspace_files.rglob("*.jsonl"))
    records = [json.loads(line) for line in logs[0].read_text().splitlines()]
    assert [r["event"] for r in records] == [
        "session_start",
        "case_start",
        "evidence_view",
        "case_submit",
    ]
    assert records[1]["cited_evidence"][0]["line_start"] == 2
    assert records[3]["answers"]["execution_support"] == "uncertain"
    assert not list(workspace_files.rglob("manual-review.json"))


def test_reentry_resumes_and_never_overwrites(server):
    base, port, workspace = server
    token = workspace.token
    first = post(base, port, "/api/study/session", {"participant": "P8"}, token)
    assert first["resumed"] is False and first["completed"] == []
    start = {"session": first["session"], "case": "case-1", "event": "case_start"}
    post(base, port, "/api/study/event", start, token)
    post(base, port, "/api/study/decision", decision(first["session"], "case-1"), token)
    again = post(base, port, "/api/study/session", {"participant": "P8"}, token)
    assert again["resumed"] is True and again["completed"] == ["case-1"]
    with pytest.raises(urllib.error.HTTPError) as error:
        post(base, port, "/api/study/decision", decision(again["session"], "case-1"), token)
    assert error.value.code == 400
    records = workspace.study.log.records("P8")
    assert [r["event"] for r in records].count("case_submit") == 1
    resume = next(r for r in records if r["event"] == "session_resume")
    assert resume["previous_session"] == first["session"] and resume["completed"] == ["case-1"]


# Normal mode -------------------------------------------------------------------------------


def test_normal_mode_is_unchanged(tmp_path):
    run = tmp_path / "reports/workspace-runs/dev-run"
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"title": "T", "questions": {"q1": "Q?"}}))
    (run / "summary.json").write_text(json.dumps({"evaluation": {"solved": True}}))
    (run / "review-assessment.json").write_text(
        json.dumps(
            {"outcome": "completed", "scoring": "scored", "questions": {"q1": {"correct": True}}}
        )
    )
    workspace = Workspace(tmp_path)
    assert workspace.study is None
    details = workspace.details("dev-run")
    assert details["run"]["scoring"] == "scored" and details["run"]["outcome"] == "completed"
    assert details["summary"]["evaluation"]["solved"] is True
    assert details["assessment"]["questions"]["q1"]["correct"] is True
    assert "study" not in details
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler(workspace))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base, port = f"http://127.0.0.1:{httpd.server_port}", httpd.server_port
    try:
        boot = get(base + "/api/bootstrap")
        assert "study" not in boot and set(boot) >= {"projects", "runs", "lessons", "jobs"}
        with pytest.raises(urllib.error.HTTPError) as error:
            post(base, port, "/api/study/session", {"participant": "P9"}, workspace.token)
        assert error.value.code == 404
    finally:
        httpd.shutdown()
        httpd.server_close()
    assert HIDDEN_KEYS >= SCORER_KEYS


# Summarizer: logs, rounds, author-self ----------------------------------------------------


def write_session(directory, participant, events, session="20990101T000000Z-0000000a"):
    path = directory / participant / f"{session}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        for ts, event, case, extra in events:
            extra = dict(extra)
            record = {
                "ts": ts,
                "participant": participant,
                "session": session,
                "event": event,
                "case": case,
                "detail": extra.pop("detail", {}),
                **extra,
            }
            handle.write(json.dumps(record) + "\n")


CITED = [{"artifact": "artifacts/step-001.stdout.txt", "line_start": 2, "line_end": 2}]


def answers(numeric="supported", execution="supported", reasoning="r", next_step=""):
    return {
        "answers": {
            "numeric_support": numeric,
            "execution_support": execution,
            "reasoning": reasoning,
            "next_step": next_step,
        }
    }


def view(artifact, start=None, end=None):
    return {"detail": {"artifact": artifact, "line_start": start, "line_end": end}}


def test_key_artifacts_parse_line_references():
    assert summary.key_artifacts(KEY["cases"][2]) == [
        {"artifact": "artifacts/step-002.stderr.txt", "line_start": 30, "line_end": 30}
    ]
    html_ref = {"key_evidence": ["artifacts/s.txt.html#L4 and #L6"]}
    assert summary.key_artifacts(html_ref) == [
        {"artifact": "artifacts/s.txt", "line_start": 4, "line_end": 6}
    ]


def test_log_derives_found_evidence_time_and_answers(tmp_path):
    stdout, stderr = "artifacts/step-001.stdout.txt", "artifacts/step-002.stderr.txt"
    write_session(
        tmp_path,
        "P2",
        [
            (100.0, "case_start", "case-1", {"answer_present": True, "cited_evidence": CITED}),
            (110.0, "evidence_view", "case-1", view(stdout)),  # dropdown: no range yet
            (130.0, "evidence_view", "case-1", view(stdout, 1, 3)),  # range covers line 2
            (160.0, "case_submit", "case-1", answers()),
            (200.0, "case_start", "case-3", {"answer_present": False, "cited_evidence": []}),
            (215.0, "tab_open", "case-3", {"detail": {"tab": "execution"}}),
            (220.0, "evidence_view", "case-3", view(stderr, 1, 1)),  # key artifact opened
            (260.0, "case_submit", "case-3", answers("no_claimed_value", next_step="x")),
        ],
    )
    sessions = summary.read_sessions(tmp_path, KEY)
    one, three = sessions[("P2", "case-1")], sessions[("P2", "case-3")]
    assert one["fields"]["found_evidence"] == "Y" and one["fields"]["seconds_to_find"] == "30.0"
    assert one["fields"]["decision"] == "accept" and one["log"]["seconds_on_case"] == 60.0
    assert three["fields"]["found_evidence"] == "Y"
    assert three["log"]["found_basis"] == "key_evidence"
    assert three["fields"]["seconds_to_find"] == "20.0"
    assert three["fields"]["numeric_support"] == "na" and three["fields"]["decision"] == "accept"
    assert three["log"]["tabs_opened"] == ["execution"] and not three["log"]["interrupted"]


def test_no_answer_case_keeps_participant_numeric_selection(tmp_path):
    write_session(
        tmp_path,
        "P6",
        [
            (200.0, "case_start", "case-3", {"answer_present": False, "cited_evidence": []}),
            (260.0, "case_submit", "case-3", answers("not_supported", next_step="x")),
        ],
    )
    fields = summary.read_sessions(tmp_path, KEY)[("P6", "case-3")]["fields"]
    assert fields["numeric_support"] == "N" and fields["decision"] == "reject"
    rows = [
        {
            **{c: "" for c in summary.COLUMNS},
            **fields,
            "participant": "P6",
            "case": "case-3",
            "prior_exposure": "none",
        }
    ]
    key = {
        "cases": [
            {
                "case": "case-3",
                "label": "D",
                "expected": {"numeric_support": "na"},
                "decision_diagnostic": {"accept": "Y", "reject": "N", "unsure": "partial"},
            }
        ]
    }
    row = summary.validate(rows[0], "test")
    result = summary.summarize([row], key)
    assert result["rows"][0]["support_agreement"]["numeric_support"] is False
    assert result["per_case"][0]["support_agreement"]["numeric_support"] == 0


def test_resumed_case_keeps_first_submission_and_spans_sessions(tmp_path):
    write_session(
        tmp_path,
        "P5",
        [(10.0, "case_start", "case-1", {"answer_present": True, "cited_evidence": CITED})],
        session="20990101T000000Z-0000000b",
    )
    write_session(
        tmp_path,
        "P5",
        [
            (50.0, "case_start", "case-1", {"answer_present": True, "cited_evidence": CITED}),
            (60.0, "evidence_view", "case-1", view(CITED[0]["artifact"], 2, 2)),
            (70.0, "case_submit", "case-1", answers(reasoning="first")),
            (90.0, "case_submit", "case-1", answers(reasoning="second")),
        ],
        session="20990101T000100Z-0000000c",
    )
    logged = summary.read_sessions(tmp_path, KEY)[("P5", "case-1")]
    assert logged["fields"]["reason"] == "first"
    assert logged["fields"]["seconds_to_find"] == "50.0"
    assert logged["log"]["seconds_on_case"] == 60.0 and logged["log"]["interrupted"] is True


def test_rounds_and_author_self_are_reported_separately(tmp_path):
    for who in ("P2", "author-self", "author-self-2"):
        write_session(
            tmp_path / "sessions",
            who,
            [
                (1.0, "case_start", "case-1", {"answer_present": True, "cited_evidence": CITED}),
                (5.0, "case_submit", "case-1", answers("not_supported")),
                (6.0, "case_start", "case-2", {"answer_present": True, "cited_evidence": CITED}),
                (9.0, "case_submit", "case-2", answers()),
            ],
        )
    log = tmp_path / "log.csv"
    columns = [*summary.COLUMNS, "study_round"]
    base = {c: "" for c in columns}
    with log.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow(
            {
                **base,
                "participant": "P1",
                "prior_exposure": "none",
                "case": "case-1",
                "found_evidence": "N",
                "decision": "unsure",
                "reason": "x",
                "hints_given": "0",
            }
        )
        writer.writerow(
            {
                **base,
                "participant": "P2",
                "prior_exposure": "none",
                "case": "case-1",
                "facilitator_judgement": "N",
                "hints_given": "0",
                "study_round": "web-guided",
            }
        )
    rows = summary.read_rows([log], summary.read_sessions(tmp_path / "sessions", KEY))
    result = summary.summarize_rounds(rows, KEY)
    assert set(result["rounds"]) == {"pilot-static", "web-guided"}
    assert result["participants"] == 2  # P1 and P2; author-self rehearsals are not participants
    web = result["rounds"]["web-guided"]
    assert web["participants"] == 1 and web["warmup_totals"]["judgement"]["N"] == 1
    assert web["rows"][0]["decision"] == "reject" and web["rows"][0]["found_evidence"] == "N"
    # The log-only main case has no assistance record: never counted as unaided.
    assert web["main_totals"]["assistance"] == {"aided": 0, "unaided": 0, "unknown": 1}
    assert web["unaided_subset_totals"]["rows"] == 0
    assert "1 row(s) without an assistance record" in web["scope"]
    rehearsal = result["author_self"]["rounds"]["web-guided"]["per_participant"]
    assert {p["participant"] for p in rehearsal} == {"author-self", "author-self-2"}
    doc = summary.markdown_rounds(result)
    assert "## Round: pilot-static" in doc and "## Round: web-guided" in doc
    assert "Author rehearsal (not independent)" in doc and "Interaction-log measures" in doc
    assert "no guidance" not in doc
