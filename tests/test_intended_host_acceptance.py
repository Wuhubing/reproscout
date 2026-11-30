"""Docker-free checks for the intended-host acceptance driver and blocked example."""

import importlib.util
import json
import shutil
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from reproscout.project_import import decode_bundle
from reproscout.review import import_review
from reproscout.tasks import write_json
from reproscout.web import Workspace, handler

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


acceptance = load("intended_host_acceptance")
blocked = load("build_blocked_example")


def test_link_checker_reports_missing_files_anchors_and_escapes(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a/view.html").write_text('<span id="L3">x</span><a href="../report.html">b</a>')
    (tmp_path / "data.json").write_text("{}")
    (tmp_path / "report.html").write_text(
        '<a href="a/view.html#L3">ok</a><a href="data.json">ok</a><a href="#top" id="top">t</a>'
        '<a href="a/view.html#L9">bad anchor</a><a href="missing.txt">bad</a>'
        '<a href="../outside.html">escape</a><img src="https://example.org/x.png">'
    )
    result = acceptance.check_links(tmp_path)
    assert result["html_files"] == 2
    assert result["external_references"] == 1
    assert result["local_references"] == 7
    assert len(result["broken"]) == 3
    assert any("missing anchor" in b for b in result["broken"])
    assert any("escapes export" in b for b in result["broken"])


def citation_run(tmp_path, view=True):
    run = tmp_path / "run"
    (run / "artifacts").mkdir(parents=True)
    (run / "artifacts/out.txt").write_text("a\nvalue 4.2\n")
    if view:
        (run / "artifacts/out.txt.html").write_text('<span id="L1"></span><span id="L2"></span>')
    ev = {"artifact": "artifacts/out.txt", "line_start": 2, "line_end": 2}
    write_json(
        run / "review-assessment.json",
        {
            "questions": {"q1": {"candidate": {"value": 4.2, "evidence": [ev]}}},
            "manual_review": {"questions": {"q1": {"evidence": [ev]}}},
            "review_history": [],
            "blocker": {"evidence": [{**ev, "line_start": 1, "line_end": 1}]},
            "partial_artifacts": ["artifacts/out.txt"],
        },
    )
    (run / "report.html").write_text('<a href="artifacts/out.txt.html#L2">c</a>')
    return run


def test_citation_check_opens_every_cited_line(tmp_path):
    result = acceptance.check_citations(citation_run(tmp_path))
    assert result["citations"] == 3 and result["opened"] == 3
    assert result["candidate_citations_linked_from_report"] == 1
    assert not result["problems"] and not result["partial_artifacts_unlinked"]


def test_citation_check_flags_missing_line_views(tmp_path):
    result = acceptance.check_citations(citation_run(tmp_path, view=False))
    assert result["opened"] == 0 and len(result["problems"]) == 3


def details_fixture(value=4.2, blocker=True):
    ev = {"artifact": "artifacts/out.txt", "line_start": 2, "line_end": 2}
    return {
        "manifest": {"questions": {"q1": "Value?"}},
        "assessment": {
            "questions": {
                "q1": {"candidate": {"value": value, "evidence": [ev]} if value else None}
            }
        },
        "blocker": {
            "reason": "Offline download failed.",
            "evidence": [{"artifact": "artifacts/err.txt", "line_start": 5, "line_end": 5}],
        }
        if blocker
        else None,
        "artifacts": {"artifacts/err.txt": {"kind": "command_stderr", "verified_execution": False}},
    }


def test_scripted_review_is_attributed_as_automated_and_conservative():
    texts = {"artifacts/out.txt": "a\nvalue 4.20\n", "artifacts/err.txt": "x\n" * 5}
    review = acceptance.scripted_review(details_fixture(), texts.__getitem__)
    assert review["reviewer_kind"] == "automated"
    assert "human" not in review["reviewer"].lower()
    assert review["questions"]["q1"]["support"] == "supported"
    missing = acceptance.scripted_review(details_fixture(9.9), texts.__getitem__)
    assert missing["questions"]["q1"]["support"] == "uncertain"
    null = acceptance.scripted_review(details_fixture(None), texts.__getitem__)
    assert null["questions"]["q1"]["support"] == "uncertain"
    assert null["questions"]["q1"]["evidence"][0]["artifact"] == "artifacts/err.txt"
    fallback = acceptance.scripted_review(details_fixture(None, False), texts.__getitem__)
    assert fallback["questions"]["q1"]["evidence"][0]["line_start"] == 5


INVENTORY = [{"path": p, "sha256": "0" * 64} for p in ("code/a.py", "code/README.md", "R.md")]
STDERR = (
    "Traceback (most recent call last):\n"
    '  File "/code/a.py", line 3, in <module>\n'
    "urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>\n"
)


def blocked_export(tmp_path, stdout=None, omit=(), reviewed=("q1", "q2"), audit_files=3):
    """A synthetic exported blocked run with the structure the controller writes."""
    run = tmp_path / "export" / "run"
    (run / "artifacts").mkdir(parents=True)
    out = "artifacts/step-002.stdout.txt"
    err = "artifacts/step-002.stderr.txt"
    if stdout is None:
        stdout = "".join(
            f"[{i}] {m} retained\n" for i, m in enumerate(acceptance.BLOCKED_STDOUT_MARKERS)
        )
    files = {
        "manifest.json": {"questions": {"q1": "A?", "q2": "B?"}, "input_inventory": INVENTORY},
        "summary.json": {},
        "source-audit.json": {
            "checked_files": audit_files,
            "unchanged": True,
            "changed_or_missing": [],
        },
        "execution-ledger.json": [
            {
                "operation": "execute_author",
                "path": acceptance.BLOCKED_SCRIPT,
                "status": "started",
                "execution_id": 1,
            },
            {"operation": "execute_author", "execution_id": 1, "status": "failed"},
        ],
        "artifact-index.json": {
            out: {"kind": "command_stdout", "execution_id": 1, "verified_execution": False},
            err: {"kind": "command_stderr", "execution_id": 1, "verified_execution": False},
        },
        "blocker.json": {
            "execution_id": 1,
            "evidence": [{"artifact": err, "line_start": 3, "line_end": 3}],
            "next_action": "Provide the input.",
        },
        "review-assessment.json": {
            "manual_review": {
                "reviewer_kind": "automated",
                "questions": {q: {"support": "uncertain"} for q in reviewed},
            }
        },
    }
    for name, value in files.items():
        if name not in omit:
            write_json(run / name, value)
    (run / "report.html").write_text("<p>report</p>")
    if "stdout" not in omit:
        (run / out).write_text(stdout)
    (run / err).write_text(STDERR)
    return run


def test_export_inspection_accepts_complete_blocked_evidence(tmp_path):
    run = blocked_export(tmp_path)
    contents = acceptance.inspect_export(run, INVENTORY, blocked=True)
    assert contents["missing_required_files"] == []
    assert contents["inventory_matches_import"] and contents["audit_matches_inventory"]
    assert contents["review_complete"] and contents["review_kind"] == "automated"
    evidence = acceptance.inspect_blocked_execution(run)
    assert evidence["failed_original_executions"] == [
        {"execution_id": 1, "path": acceptance.BLOCKED_SCRIPT}
    ]
    assert evidence["stdout_nonempty"] and evidence["stdout_markers_missing"] == []
    assert evidence["blocker_execution_failed"]
    assert evidence["blocker_evidence"] == evidence["blocker_evidence_on_signature"] == 1


def test_export_inspection_flags_omitted_audit_and_ledger(tmp_path):
    run = blocked_export(tmp_path, omit=("source-audit.json", "execution-ledger.json"))
    contents = acceptance.inspect_export(run, INVENTORY, blocked=True)
    assert set(contents["missing_required_files"]) == {"source-audit.json", "execution-ledger.json"}
    assert not contents["audit_matches_inventory"]
    assert acceptance.inspect_blocked_execution(run)["failed_original_executions"] == []


def test_export_inspection_flags_audit_inventory_mismatch_and_partial_review(tmp_path):
    run = blocked_export(tmp_path, reviewed=("q1",), audit_files=2)
    contents = acceptance.inspect_export(run, INVENTORY, blocked=True)
    assert not contents["audit_matches_inventory"]
    assert not contents["review_complete"] and contents["reviewed_questions"] == 1
    assert not acceptance.inspect_export(run, INVENTORY[:2])["inventory_matches_import"]


def test_blocked_inspection_flags_empty_or_missing_partial_stdout(tmp_path):
    empty = acceptance.inspect_blocked_execution(blocked_export(tmp_path / "a", stdout=""))
    assert not empty["stdout_nonempty"]
    assert empty["stdout_markers_missing"] == list(acceptance.BLOCKED_STDOUT_MARKERS)
    missing = acceptance.inspect_blocked_execution(blocked_export(tmp_path / "b", omit=("stdout",)))
    assert not missing["stdout_nonempty"]


def test_blocked_inspection_rejects_output_from_a_successful_execution(tmp_path):
    run = blocked_export(tmp_path)
    ledger = json.loads((run / "execution-ledger.json").read_text())
    ledger[1]["status"] = "succeeded"
    write_json(run / "execution-ledger.json", ledger)
    evidence = acceptance.inspect_blocked_execution(run)
    assert evidence["stdout_artifacts"] == [] and evidence["stderr_signature_lines"] == []
    assert not evidence["blocker_execution_failed"]


def test_blocked_markers_and_signature_match_the_fixture():
    script = blocked.FILES["code/external_validation.py"][0].decode()
    assert all(marker in script for marker in acceptance.BLOCKED_STDOUT_MARKERS)
    assert acceptance.BLOCKER_SIGNATURE.match(STDERR.splitlines()[-1])
    assert not acceptance.BLOCKER_SIGNATURE.match("FileNotFoundError: external_cohort.csv")


def measurements(tmp_path, **overrides):
    blocked_run = blocked_export(tmp_path)
    done_contents = acceptance.inspect_export(blocked_run, INVENTORY)
    run = {
        "import": {"status": 201},
        "job_status": "finished",
        "source_audit_unchanged": True,
        "infrastructure_failure": False,
        "review": {"status": 201},
        "export_contents": done_contents,
        "links": {"html_files": 3, "local_references": 9, "broken": []},
        "citations": {
            "citations": 2,
            "opened": 2,
            "candidate_citations": 1,
            "candidate_citations_linked_from_report": 1,
            "problems": [],
            "partial_artifacts_unlinked": [],
        },
        "model_calls": 4,
        "cost_estimated_usd": 0.01,
        "cost_uncached_upper_usd": 0.02,
    }
    m = {
        "mode": "intended_host",
        "install": {"exit_code": 0, "stdout": "noise"},
        "doctor": {"exit_code": 0, "parsed": {"docker": {"ok": True}, "compose": {"ok": True}}},
        "image": {"exit_code": 0},
        "tests": {"exit_code": 0},
        "runs": {
            "completed": {**run, "outcome": "completed"},
            "blocked": {
                **run,
                "outcome": "blocked",
                "executions": {"failed": 1},
                "blocker": {"next_action": "Provide the input."},
                "partial_artifacts": 2,
                "export": {"has_blocker_json": True},
                "export_contents": acceptance.inspect_export(blocked_run, INVENTORY, True),
                "blocked_evidence": acceptance.inspect_blocked_execution(blocked_run),
            },
        },
        "persistence": {"all_persisted": True},
        "errors": [],
    }
    m.update(overrides)
    return m


def failures_after(tmp_path, change):
    m = measurements(tmp_path)
    change(m)
    report = acceptance.build_report(m)
    assert report["status"] == "failed"
    return set(report["failures"])


def test_report_status_is_derived_from_measurements(tmp_path):
    report = acceptance.build_report(measurements(tmp_path))
    assert report["status"] == "passed" and not report["failures"]
    assert report["totals"]["model_calls"] == 8
    assert "stdout" not in report["install"]

    def change(m):
        m["runs"]["blocked"]["blocker"] = None
        m["persistence"] = {"all_persisted": False}

    assert {"blocked_blocker_record", "restart_persistence"} <= failures_after(
        tmp_path / "x", change
    )
    errored = acceptance.build_report(
        measurements(tmp_path / "y", errors=["AcceptanceError: pull failed"])
    )
    assert errored["status"] == "failed" and errored["failures"][0].startswith("Acceptance")


def test_report_fails_when_exported_audit_or_ledger_is_omitted(tmp_path):
    run = blocked_export(tmp_path / "run", omit=("source-audit.json", "execution-ledger.json"))

    def change(m):
        for label in ("completed", "blocked"):
            m["runs"][label]["export_contents"] = acceptance.inspect_export(run, INVENTORY, True)
        m["runs"]["blocked"]["blocked_evidence"] = acceptance.inspect_blocked_execution(run)

    failures = failures_after(tmp_path, change)
    assert {
        "completed_export_required_files",
        "blocked_export_required_files",
        "completed_export_audit_matches_inventory",
        "blocked_failed_original_execution",
        "blocked_partial_stdout_retained",
        "blocked_stderr_signature_retained",
    } <= failures


def test_report_fails_on_empty_partial_stdout(tmp_path):
    run = blocked_export(tmp_path / "run", stdout="")

    def change(m):
        m["runs"]["blocked"]["blocked_evidence"] = acceptance.inspect_blocked_execution(run)

    assert failures_after(tmp_path, change) == {"blocked_partial_stdout_retained"}


def test_report_fails_on_zero_or_absent_citations_and_links(tmp_path):
    def change(m):
        m["runs"]["completed"]["citations"] = {
            "citations": 0,
            "opened": 0,
            "candidate_citations": 0,
            "candidate_citations_linked_from_report": 0,
            "problems": [],
            "partial_artifacts_unlinked": [],
        }
        m["runs"]["blocked"]["citations"] = {}
        m["runs"]["blocked"]["links"] = {}

    assert failures_after(tmp_path, change) == {
        "completed_citations_open",
        "completed_candidate_citations_linked",
        "blocked_citations_open",
        "blocked_report_links_resolve",
    }


def test_report_fails_when_candidate_citations_become_unlinked(tmp_path):
    def change(m):
        m["runs"]["completed"]["citations"]["candidate_citations_linked_from_report"] = 0

    assert failures_after(tmp_path, change) == {"completed_candidate_citations_linked"}


def test_report_fails_on_incomplete_review_coverage(tmp_path):
    run = blocked_export(tmp_path / "run", reviewed=("q1",))

    def change(m):
        m["runs"]["blocked"]["export_contents"] = acceptance.inspect_export(run, INVENTORY, True)

    assert failures_after(tmp_path, change) == {"blocked_review_covers_all_questions"}


@pytest.mark.parametrize("bad", ["missing", None, -1.0, float("nan"), True, "4"])
def test_missing_or_invalid_telemetry_fails_and_totals_stay_null(tmp_path, bad):
    def change(m):
        if bad == "missing":
            m["runs"]["completed"].pop("cost_estimated_usd")
        else:
            m["runs"]["completed"]["cost_estimated_usd"] = bad

    m = measurements(tmp_path)
    change(m)
    report = acceptance.build_report(m)
    assert report["status"] == "failed"
    assert report["failures"] == ["completed_telemetry_valid"]
    assert report["totals"] is None


def test_zero_or_null_model_calls_fail_for_real_controller_runs(tmp_path):
    for value in (0, None):
        m = measurements(tmp_path / str(value))
        m["runs"]["blocked"]["model_calls"] = value
        report = acceptance.build_report(m)
        assert report["failures"] == ["blocked_telemetry_valid"] and report["totals"] is None


def test_dry_run_report_omits_execution_gates_and_costs(tmp_path):
    m = measurements(tmp_path, mode="dry_run")
    m.pop("image")
    for run in m["runs"].values():
        run.pop("model_calls")
    report = acceptance.build_report(m)
    assert report["status"] == "passed"
    assert "image_pulled" not in report["gates"]
    assert "blocked_outcome_blocked" not in report["gates"]
    assert "completed_telemetry_valid" not in report["gates"]
    assert report["totals"] is None


def test_doctor_reports_missing_or_failing_docker_without_crashing(monkeypatch, capsys):
    import subprocess

    from reproscout import cli

    def missing(*args, **kwargs):
        raise FileNotFoundError("docker")

    monkeypatch.setattr(sys, "argv", ["reproscout", "doctor"])
    monkeypatch.setattr(cli.subprocess, "run", missing)
    cli.main()
    data = json.loads(capsys.readouterr().out)
    assert data["docker"]["ok"] is False and "not found" in data["docker"]["error"]
    assert data["compose"]["ok"] is False

    def failing(command, **kwargs):
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="daemon down")

    monkeypatch.setattr(cli.subprocess, "run", failing)
    cli.main()
    data = json.loads(capsys.readouterr().out)
    assert data["docker"] == {"ok": False, "stdout": ""}


def test_blocked_example_is_reproducible_and_accepted_by_import(tmp_path):
    body, manifest = blocked.bundle()
    assert body == blocked.bundle()[0]
    assert body == blocked.ZIP_PATH.read_bytes()
    assert json.loads(blocked.MANIFEST_PATH.read_text()) == manifest
    decoded, prepared, _ = decode_bundle(body)
    diabetes = json.loads(
        (ROOT / "manifests/import-examples/sklearn-diabetes-ols-102.json").read_text()
    )
    assert decoded["image"] == diabetes["image"]
    script = blocked.FILES["code/external_validation.py"][0].decode()
    assert "/data/external_cohort.csv" in script and "urlretrieve" in script
    assert not any(e["path"].startswith("data/") for e in decoded["input_inventory"])
    result = Workspace(tmp_path).import_bundle(body)
    assert result["id"] == blocked.TASK_ID and result["input_files"] == 3
    assert blocked.main(["--check"]) == 0


def test_review_kind_automated_is_accepted_but_unknown_kinds_are_not(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "out.txt").write_text("1\n")
    write_json(run / "manifest.json", {"questions": {"q1": "?"}})
    write_json(run / "artifact-index.json", {"out.txt": {"kind": "command_stdout"}})
    record = {
        "run_id": "run",
        "reviewer": "script",
        "reviewer_kind": "robot",
        "questions": {
            "q1": {
                "support": "uncertain",
                "rationale": "r",
                "evidence": [{"artifact": "out.txt", "line_start": 1, "line_end": 1}],
            }
        },
    }
    write_json(tmp_path / "r.json", record)
    with pytest.raises(ValueError, match="reviewer_kind"):
        import_review(run, tmp_path / "r.json")
    write_json(tmp_path / "r.json", {**record, "reviewer_kind": "automated"})
    assert import_review(run, tmp_path / "r.json")["manual_review"]["reviewer_kind"] == "automated"


def test_driver_api_calls_import_review_export_and_link_check(tmp_path):
    source = ROOT / acceptance.DRY_RUN_SOURCES["completed"]
    shutil.copytree(source, tmp_path / "reports/workspace-runs" / source.name)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler(Workspace(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = acceptance.Client(server.server_port)
        client.bootstrap()
        assert acceptance.import_example(client, "blocked")["status"] == 201
        with pytest.raises(acceptance.AcceptanceError, match="HTTP 400"):
            acceptance.import_example(client, "blocked")
        described = acceptance.describe_run(client, source.name)
        assert described["measured"]["outcome"] == "completed"
        review = acceptance.review_run(client, source.name, described["details"])
        assert review["status"] == 201 and set(review["decisions"]) == {"q1", "q2", "q3"}
        inventory = json.loads((source / "manifest.json").read_text())["input_inventory"]
        exported = acceptance.export_run(
            client, source.name, "completed", tmp_path / "evidence", inventory
        )
        contents = exported["export_contents"]
        assert contents["missing_required_files"] == [] and contents["audit_matches_inventory"]
        assert contents["review_complete"] and contents["review_kind"] == "automated"
        assert exported["links"]["html_files"] >= 2 and not exported["links"]["broken"]
        assert exported["citations"]["opened"] == exported["citations"]["citations"] > 0
    finally:
        server.shutdown()
        server.server_close()


def test_report_fails_when_only_an_exported_inventory_hash_changes(tmp_path):
    """Review probe 1: same filenames, different SHA-256 values."""
    run = blocked_export(tmp_path / "run")
    manifest = json.loads((run / "manifest.json").read_text())
    for entry in manifest["input_inventory"]:
        entry["sha256"] = "f" * 64
    write_json(run / "manifest.json", manifest)
    contents = acceptance.inspect_export(run, INVENTORY, blocked=True)
    assert not contents["inventory_matches_import"]
    assert contents["inventory_entries_differing"] == sorted(e["path"] for e in INVENTORY)

    def change(m):
        m["runs"]["blocked"]["export_contents"] = contents

    assert failures_after(tmp_path, change) == {"blocked_export_inventory_matches_import"}


def test_inventory_rejects_duplicates_missing_hashes_and_changed_metadata(tmp_path):
    assert acceptance.inventory_by_path(INVENTORY + INVENTORY[:1]) is None
    assert acceptance.inventory_by_path([{"path": "code/a.py"}]) is None
    assert acceptance.inventory_by_path([]) is None
    run = blocked_export(tmp_path)
    sized = [{**e, "bytes": 10} for e in INVENTORY]
    assert not acceptance.inspect_export(run, sized)["inventory_matches_import"]


def test_candidate_links_must_target_each_cited_line(tmp_path):
    """Review probe 2: three citations into one file, but only line 1 is linked."""
    run = tmp_path / "run"
    (run / "artifacts").mkdir(parents=True)
    name = "artifacts/out.txt"
    (run / name).write_text("a\nb\nc\nd\n")
    (run / (name + ".html")).write_text("".join(f'<span id="L{i}"></span>' for i in range(1, 5)))
    cited = {
        f"q{n}": {
            "candidate": {
                "value": n,
                "evidence": [{"artifact": name, "line_start": n, "line_end": n}],
            }
        }
        for n in (1, 3, 4)
    }
    write_json(run / "review-assessment.json", {"questions": cited})
    (run / "report.html").write_text(
        "".join(f'<a href="{name}.html#L{n}">x</a>' for n in (1, 3, 4))
    )
    full = acceptance.check_citations(run)
    assert full["candidate_citations"] == full["candidate_citations_linked_from_report"] == 3
    # Only line 1 linked; a wrong-line link and bare text for lines 3/4 must not count.
    (run / "report.html").write_text(
        f'<a href="{name}.html#L1">x</a><a href="{name}.html#L2">wrong</a>'
        f"<p>{name}.html#L3 {name}.html#L4</p>"
    )
    partial = acceptance.check_citations(run)
    assert partial["candidate_citations_linked_from_report"] == 1

    def change(m):
        m["runs"]["completed"]["citations"].update(
            candidate_citations=partial["candidate_citations"],
            candidate_citations_linked_from_report=partial[
                "candidate_citations_linked_from_report"
            ],
        )

    assert failures_after(tmp_path, change) == {"completed_candidate_citations_linked"}


def test_blocker_evidence_must_belong_to_the_blockers_execution(tmp_path):
    """Review probe 3: two failed executions; blocker names 2, evidence belongs to 1."""
    run = blocked_export(tmp_path / "run")
    ledger = json.loads((run / "execution-ledger.json").read_text())
    ledger += [
        {
            "operation": "execute_author",
            "path": acceptance.BLOCKED_SCRIPT,
            "status": "started",
            "execution_id": 2,
        },
        {"operation": "execute_author", "execution_id": 2, "status": "failed"},
    ]
    write_json(run / "execution-ledger.json", ledger)
    blocker = json.loads((run / "blocker.json").read_text())
    blocker["execution_id"] = 2
    write_json(run / "blocker.json", blocker)
    evidence = acceptance.inspect_blocked_execution(run)
    assert evidence["blocker_execution_failed"] and evidence["stdout_artifacts"] == []
    assert evidence["blocker_evidence_on_signature"] == 0

    def change(m):
        m["runs"]["blocked"]["blocked_evidence"] = evidence

    assert failures_after(tmp_path, change) == {
        "blocked_partial_stdout_retained",
        "blocked_stderr_signature_retained",
    }


def test_blocker_execution_must_be_the_fixture_script(tmp_path):
    evidence = acceptance.inspect_blocked_execution(
        blocked_export(tmp_path / "run"), script="/code/other.py"
    )
    assert not evidence["blocker_execution_is_fixture_script"]

    def change(m):
        m["runs"]["blocked"]["blocked_evidence"] = evidence

    assert failures_after(tmp_path, change) == {"blocked_failed_original_execution"}


def test_provider_config_records_host_and_counting_but_never_the_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret-value-1234567890")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://parley.api.mit.edu/v1")
    monkeypatch.setenv("REPROSCOUT_REQUEST_COUNTING", "local_conservative_estimate")
    config = acceptance.provider_config()
    assert config["base_url_host"] == "parley.api.mit.edu"
    assert config["request_counting"] == "local_conservative_estimate"
    assert "sk-test" not in json.dumps(config)
    env = acceptance.quiet_env()
    assert "OPENAI_API_KEY" not in env
    assert env["OPENAI_BASE_URL"] == "https://parley.api.mit.edu/v1"
    assert env["REPROSCOUT_REQUEST_COUNTING"] == "local_conservative_estimate"
    monkeypatch.delenv("OPENAI_BASE_URL")
    monkeypatch.delenv("REPROSCOUT_REQUEST_COUNTING")
    default = acceptance.provider_config()
    assert default["base_url_host"] is None and default["base_url_default"]
    assert default["request_counting"] == acceptance.DEFAULT_COUNTING


def test_tiktoken_prewarm_exports_cache_dir_under_runner_temp(tmp_path, monkeypatch):
    monkeypatch.delenv("TIKTOKEN_CACHE_DIR", raising=False)
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path / "runner"))
    calls = []

    def fake(name, command, evidence, timeout=900, **kwargs):
        calls.append((command, dict(acceptance.quiet_env())))
        cache = Path(acceptance.os.environ["TIKTOKEN_CACHE_DIR"])
        (cache / "encoding-file").write_text("x")
        return {"exit_code": 0, "seconds": 0.1, "stdout": "o200k_base 200019\n"}

    monkeypatch.setattr(acceptance, "run_command", fake)
    result = acceptance.prewarm_tiktoken(tmp_path / "evidence", tmp_path / "scratch")
    assert acceptance.os.environ["TIKTOKEN_CACHE_DIR"] == str(tmp_path / "runner/tiktoken-cache")
    assert result["exit_code"] == 0 and result["cache_files"] == 1
    assert result["cache_dir_under_runner_temp"] and result["encoding"].startswith("o200k_base")
    assert "o200k_base" in calls[0][0][-1]
    assert calls[0][1]["TIKTOKEN_CACHE_DIR"] == str(tmp_path / "runner/tiktoken-cache")


def test_scope_names_the_measured_host_and_only_claims_the_target_on_amd64_linux(tmp_path):
    def scope(host):
        m = measurements(tmp_path / str(len(list(tmp_path.iterdir()))), host=host)
        return acceptance.build_report(m)["scope"]["host"]

    target = {"system": "Linux", "machine": "x86_64", "os": "Ubuntu 24.04.3 LTS"}
    assert scope(target).startswith("Fresh documented-target VM")
    assert scope({**target, "machine": "AMD64"}).startswith("Fresh documented-target VM")
    linux_arm = scope({**target, "machine": "aarch64"})
    assert linux_arm.startswith("NOT the documented deployment target") and "aarch64" in linux_arm
    mac = {
        "system": "Darwin",
        "machine": "arm64",
        "os": "macOS-27.0-arm64-arm-64bit",
        "docker_server": "29.1 arm64",
    }
    text = scope(mac)
    assert text.startswith("NOT the documented deployment target")
    assert "Darwin arm64" in text and "29.1 arm64" in text and "documented-target VM" not in text
    assert scope(None).startswith("Driver host not recorded")
