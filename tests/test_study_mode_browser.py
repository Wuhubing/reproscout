"""End-to-end study-mode check in a real browser against the built bundle (synthetic runs).

Drives the ordinary participant paths that reveal evidence (dropdown then cited link, range
inputs, cited image), a tab switch while drafting, and reload-and-resume, then feeds the
resulting interaction log to the summarizer. Skipped when Playwright is not installed:

    uv run --with playwright pytest -q tests/test_study_mode_browser.py
"""

import importlib.util
import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from study_fixture import KEY, make_root

from reproscout.web import handler, study_workspace

sync_api = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def live(tmp_path):
    spec = make_root(tmp_path)
    load("build_review_study_workspace").build(
        tmp_path, spec, tmp_path / "private/review-study/workspace"
    )
    workspace = study_workspace(tmp_path, Path("private/review-study/workspace"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler(workspace))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}/", workspace
    finally:
        httpd.shutdown()
        httpd.server_close()


def start(page, url, code="PB"):
    page.goto(url)
    page.fill("input[placeholder=P2]", code)
    page.click("text=I agree, start the review")
    page.wait_for_selector(".study-strip")


def decide(page, numeric, execution, reason, next_step=""):
    page.check(f"input[name=numeric][value={numeric}]")
    page.check(f"input[name=execution][value={execution}]")
    page.fill("#study-decision textarea >> nth=0", reason)
    if next_step:
        page.fill("#study-decision textarea >> nth=1", next_step)


def test_browser_paths_are_logged_drafts_survive_and_reload_resumes(live):
    url, workspace = live
    summary = load("summarize_review_study")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        start(page, url)
        assert "CASE 1 OF 4" in page.inner_text(".study-header")
        # Path 1: choose the cited artifact in the dropdown, then use the cited-output link.
        page.select_option("#study-evidence select", "artifacts/step-001.stdout.txt")
        page.wait_for_timeout(700)
        page.click("text=Open cited output")
        page.wait_for_timeout(700)
        assert "loss: 7.25" in page.inner_text(".code-view .highlight")
        # Drafts survive a tab switch and a reload in the same tab.
        decide(page, "supported", "supported", "draft reason")
        page.click(".tabs button >> text=Source integrity")
        page.click(".tabs button >> nth=0")
        assert page.input_value("#study-decision textarea >> nth=0") == "draft reason"
        assert page.is_checked("input[name=numeric][value=supported]")
        page.reload()
        start(page, url)
        assert "CASE 1 OF 4" in page.inner_text(".study-header")
        assert page.input_value("#study-decision textarea >> nth=0") == "draft reason"
        page.click("text=Save and continue")
        page.wait_for_selector("text=CASE 2 OF 4")
        # Reload resumes at the first case without a saved decision.
        page.reload()
        start(page, url)
        assert "CASE 2 OF 4" in page.inner_text(".study-header")
        assert "Continuing your review" in page.inner_text("main")
        decide(page, "uncertain", "not_supported", "changed file")
        page.click("text=Save and continue")
        page.wait_for_selector("text=CASE 3 OF 4")
        # Path 2: no citation; open the stderr artifact and type a line range.
        page.select_option("#study-evidence select", "artifacts/step-002.stderr.txt")
        page.wait_for_timeout(500)
        page.fill("input[aria-label='Evidence start line']", "30")
        page.fill("input[aria-label='Evidence end line']", "30")
        page.wait_for_timeout(700)
        assert "could not resolve" in page.inner_text(".code-view .highlight")
        decide(page, "no_claimed_value", "supported", "blocked", "provide dependency")
        page.click("text=Save and continue")
        page.wait_for_selector("text=CASE 4 OF 4")
        # Path 3: a cited image.
        page.click("text=Open cited output")
        page.wait_for_selector("img.evidence-image")
        page.wait_for_timeout(700)
        decide(page, "supported", "supported", "figure")
        page.click("text=Save and continue")
        page.wait_for_selector("text=Thank you")
        browser.close()
    assert not errors
    directory = workspace.study.log.directory
    records = workspace.study.log.records("PB")
    views = [r["detail"] for r in records if r["event"] == "evidence_view"]
    assert {
        "artifact": "artifacts/step-001.stdout.txt",
        "line_start": 2,
        "line_end": 2,
    }.items() <= (next(v for v in views if v.get("line_start") == 2).items())
    assert any(v.get("line_start") == 30 and v.get("line_end") == 30 for v in views)
    assert any(v.get("image") for v in views)
    assert [r["case"] for r in records if r["event"] == "case_submit"] == [
        "case-1",
        "case-2",
        "case-3",
        "case-4",
    ]
    assert sum(r["event"] == "session_resume" for r in records) == 2
    sessions = summary.read_sessions(directory, KEY)
    for case in ("case-1", "case-3", "case-4"):
        assert sessions[("PB", case)]["fields"]["found_evidence"] == "Y", case
        assert sessions[("PB", case)]["fields"]["seconds_to_find"]
    assert sessions[("PB", "case-1")]["log"]["interrupted"] is True
    assert sessions[("PB", "case-3")]["fields"]["numeric_support"] == "na"
    assert json.dumps(records).count("draft reason") == 1  # only the submitted answer


def open_figure_case(url, workspace, page, code):
    """Record decisions for cases 1-3 server-side, then resume in the browser at case 4."""
    session = workspace.study.log.start(code)["session"]
    for case in ("case-1", "case-2", "case-3"):
        workspace.study.event({"session": session, "case": case, "event": "case_start"})
        workspace.study.decision(
            {
                "session": session,
                "case": case,
                "numeric_support": "uncertain",
                "execution_support": "uncertain",
                "reasoning": "setup",
            }
        )
    start(page, url, code)
    assert "CASE 4 OF 4" in page.inner_text(".study-header")


def image_events(workspace, code):
    return [
        r
        for r in workspace.study.log.records(code)
        if r["case"] == "case-4" and r["event"] in ("evidence_view", "image_load_failed")
    ]


def test_delayed_image_is_logged_only_after_it_loads(live):
    url, workspace = live
    held = []
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        open_figure_case(url, workspace, page, "PIMG1")
        page.route("**/api/runs/case-4/evidence*", lambda route: held.append(route))
        page.click("text=Open cited output")
        page.wait_for_timeout(1200)
        assert held, "image request was not intercepted"
        assert image_events(workspace, "PIMG1") == []  # nothing before the image is displayed
        held[0].continue_()
        page.wait_for_function(
            "() => document.querySelector('img.evidence-image')?.naturalWidth > 0"
        )
        page.wait_for_timeout(700)
        browser.close()
    events = image_events(workspace, "PIMG1")
    assert [e["event"] for e in events] == ["evidence_view"]
    assert events[0]["detail"]["image"] is True


def test_failed_image_is_not_evidence_found(live):
    url, workspace = live
    summary = load("summarize_review_study")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        open_figure_case(url, workspace, page, "PIMG2")
        page.route("**/api/runs/case-4/evidence*", lambda route: route.abort())
        page.click("text=Open cited output")
        page.wait_for_selector("text=Image could not be loaded")
        page.wait_for_timeout(700)
        decide(page, "uncertain", "uncertain", "image did not load")
        page.click("text=Save and continue")
        page.wait_for_selector("text=Thank you")
        browser.close()
    events = image_events(workspace, "PIMG2")
    assert [e["event"] for e in events] == ["image_load_failed"]
    logged = summary.read_sessions(workspace.study.log.directory, KEY)[("PIMG2", "case-4")]
    assert logged["fields"]["found_evidence"] == "N"
    assert logged["fields"]["seconds_to_find"] == ""
    assert logged["log"]["image_load_failures"] == 1
