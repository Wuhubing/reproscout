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


def measurements(**overrides):
    run = {
        "import": {"status": 201},
        "job_status": "finished",
        "source_audit_unchanged": True,
        "infrastructure_failure": False,
        "review": {"status": 201},
        "links": {"html_files": 3, "broken": []},
        "citations": {
            "citations": 2,
            "opened": 2,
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
            },
        },
        "persistence": {"all_persisted": True},
        "errors": [],
    }
    m.update(overrides)
    return m


def test_report_status_is_derived_from_measurements():
    report = acceptance.build_report(measurements())
    assert report["status"] == "passed" and not report["failures"]
    assert report["totals"]["model_calls"] == 8
    assert "stdout" not in report["install"]
    m = measurements()
    m["runs"]["blocked"]["blocker"] = None
    m["persistence"] = {"all_persisted": False}
    failed = acceptance.build_report(m)
    assert failed["status"] == "failed"
    assert {"blocked_blocker_record", "restart_persistence"} <= set(failed["failures"])
    errored = acceptance.build_report(measurements(errors=["AcceptanceError: pull failed"]))
    assert errored["status"] == "failed" and errored["failures"][0].startswith("Acceptance")


def test_dry_run_report_omits_execution_gates_and_costs():
    m = measurements(mode="dry_run")
    m.pop("image")
    report = acceptance.build_report(m)
    assert report["status"] == "passed"
    assert (
        "image_pulled" not in report["gates"] and "blocked_outcome_blocked" not in report["gates"]
    )
    assert report["totals"] is None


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
        exported = acceptance.export_run(client, source.name, "completed", tmp_path / "evidence")
        assert exported["links"]["html_files"] >= 2 and not exported["links"]["broken"]
        assert exported["citations"]["opened"] == exported["citations"]["citations"] > 0
    finally:
        server.shutdown()
        server.server_close()
