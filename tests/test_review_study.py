"""Independent review study pack builder and session-log summarizer.

All tests use a synthetic case specification and key; the real study key is private.
"""

import csv
import importlib.util
import json
import re
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "deliverables/review-study"
RUN_1 = "reports/workspace-runs/20261119T035641056702Z-sklearn-diabetes-ols-102-run-A1"
RUN_2 = "reports/runs/20261118T174126892319Z-capsule-1724988-run-B1"
RUN_3 = "reports/workspace-runs/20261119T025816155426Z-capsule-0940461-run-A1"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pack = load("build_review_study_pack")
summary = load("summarize_review_study")

SYNTHETIC_SPEC = {
    "seed": 7,
    "order": {"first": ["W"], "shuffle": ["X", "Y"], "before": [["Y", "X"]]},
    "cases": [
        {
            "label": "W",
            "source": RUN_1,
            "question_id": "q2",
            "warmup": True,
            "sanitize": "strip_prior_review",
            "role": "synthetic-w",
        },
        {"label": "X", "source": RUN_2, "question_id": "q2", "role": "synthetic-x"},
        {
            "label": "Y",
            "source": RUN_3,
            "question_id": "q1",
            "role": "synthetic-y",
            "answer": "SYNTHETIC-SECRET-MARKER",
        },
    ],
}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    base = tmp_path_factory.mktemp("study")
    spec = base / "private/spec.json"
    spec.parent.mkdir()
    spec.write_text(json.dumps(SYNTHETIC_SPEC))
    out = base / "public"
    return out, base / "private", pack.build(ROOT, spec, out, base / "private")


def test_case_folders_are_neutral_and_order_follows_spec(built):
    out, _, key = built
    names = sorted(p.name for p in (out / "pack").iterdir() if p.is_dir())
    assert names == ["case-1", "case-2", "case-3"]
    assert [c["label"] for c in key["cases"]] == ["W", "Y", "X"]


def test_every_link_resolves_and_hashes_match(built):
    out, _, key = built
    assert pack.verify_links(out / "pack") == key["links_checked"] > 0
    for case in key["cases"]:
        for rel, digest in case["files"].items():
            assert pack.sha256(out / "pack" / case["case"] / rel) == digest


def test_broken_link_fails_loudly(tmp_path):
    (tmp_path / "case-1").mkdir()
    (tmp_path / "case-1/report.html").write_text('<a href="artifacts/missing.txt">x</a>')
    with pytest.raises(pack.PackError, match="broken link"):
        pack.verify_links(tmp_path)
    (tmp_path / "case-1/report.html").write_text('<a href="../../outside.txt">x</a>')
    with pytest.raises(pack.PackError, match="escapes"):
        pack.verify_links(tmp_path)


def test_missing_anchor_and_external_resource_fail(tmp_path):
    (tmp_path / "a.html").write_text('<span id="L1"></span>')
    (tmp_path / "report.html").write_text('<a href="a.html#L9">x</a>')
    with pytest.raises(pack.PackError, match="missing anchor"):
        pack.verify_links(tmp_path)
    (tmp_path / "report.html").write_text('<script src="https://cdn.example/x.js"></script>')
    with pytest.raises(pack.PackError, match="external resource"):
        pack.verify_links(tmp_path)


def test_key_is_private_and_absent_from_zip(built):
    out, private, key = built
    assert (private / "case-key.json").is_file() and (private / "answer-sheet.md").is_file()
    assert not list(out.rglob("case-key.json")) and not list(out.rglob("answer-sheet.md"))
    with zipfile.ZipFile(out / pack.ZIP_NAME) as archive:
        names = archive.namelist()
        text = b"".join(archive.read(n) for n in names)
    assert "reproscout-review-study/index.html" in names
    assert not any(re.search(r"case-key|answer-sheet|answers?\.json|/private/", n) for n in names)
    assert b"SYNTHETIC-SECRET-MARKER" not in text and b"synthetic-x" not in text
    for case in key["cases"]:
        assert case["run_id"] not in " ".join(names)


def test_private_output_inside_public_tree_is_refused(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(SYNTHETIC_SPEC))
    with pytest.raises(pack.PackError, match="private output"):
        pack.build(ROOT, spec, tmp_path / "out", tmp_path / "out/private")


def test_study_copy_strips_prior_review_but_keeps_evidence(built):
    out, _, key = built
    case = out / "pack/case-1"
    original = json.loads((ROOT / RUN_1 / "review-assessment.json").read_text())
    assert original["manual_review"] and original["review_history"]
    copy = json.loads((case / "review-assessment.json").read_text())
    assert copy == {**original, "manual_review": None, "review_history": []}
    report = (case / "report.html").read_text()
    assert "Needs review" in report and "first-use-walkthrough" not in report
    assert "rationale" not in report
    assert key["cases"][0]["study_copy"]["original_report_sha256"] == pack.sha256(
        ROOT / RUN_1 / "report.html"
    )


def test_committed_participant_reports_carry_no_prior_adjudication():
    reports = sorted((STUDY / "pack").glob("case-*/report.html"))
    assert reports
    for report in reports:
        text = report.read_text()
        assert "rationale" not in text and "first-use-walkthrough" not in text
        assessment = report.parent / "review-assessment.json"
        if assessment.exists():
            record = json.loads(assessment.read_text())
            assert record["manual_review"] is None and record["review_history"] == []


def test_instructions_use_one_neutral_question(built):
    out, _, key = built
    markdown = (out / "participant-instructions.md").read_text()
    rendered = (out / "participant-instructions.html").read_text()
    assert "Use only the supplied offline export" in markdown
    for case in key["cases"]:
        assert case["question"] in markdown
        assert "as a run of the supplied original author code and data" in case["participant_task"]
    for word in ("violated", "blocked", "unsupported", "changed", "modified", "tamper"):
        assert word not in markdown.lower()
    assert "http" not in rendered and "<script" not in rendered


LEAK_TERMS = re.compile(
    r"violated|unsupported|my_datasets|coefficient|do not accept|ground_truth|decision_scoring"
    r"|capsule-\d+-run|warm-up; supported",
    re.IGNORECASE,
)


def test_committed_study_metadata_has_no_key_content():
    tracked = subprocess.run(
        [
            "git",
            "ls-files",
            "deliverables/review-study",
            "docs/independent-review-study.md",
            "reports/independent-review-study.json",
            "scripts/build_review_study_pack.py",
            "scripts/summarize_review_study.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert not any(
        "case-key" in p or "answer-sheet" in p or p.startswith("private/") for p in tracked
    )
    # Sessions are finished, so the results page and JSON may now name case types; the
    # participant-facing materials and the scripts must still carry no key content.
    checked = [
        STUDY / "protocol-template.md",
        STUDY / "session-log-template.csv",
        STUDY / "participant-instructions.md",
        ROOT / "scripts/build_review_study_pack.py",
        ROOT / "scripts/summarize_review_study.py",
    ]
    for path in checked:
        found = LEAK_TERMS.search(path.read_text())
        assert not found, f"{path}: {found.group(0)}"


# Summarizer ---------------------------------------------------------------------------

KEY = {
    "seed": 1,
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
            "label": "X",
            "role": "x",
            "requires_next_step": True,
            "expected": {"numeric_support": "na", "original_execution_support": "Y"},
            "decision_diagnostic": {"accept": "Y", "reject": "N", "unsure": "partial"},
        },
        {
            "case": "case-3",
            "label": "Y",
            "role": "y",
            "decision_diagnostic": {"accept": "Y", "reject": "Y", "unsure": "Y"},
        },
    ],
}


def write_log(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=summary.COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in summary.COLUMNS})


def row(**fields):
    base = {
        "participant": "P1",
        "prior_exposure": "none",
        "found_evidence": "Y",
        "decision": "accept",
        "reason": "cited line",
        "hints_given": "0",
    }
    return {**base, **fields}


def run(tmp_path, rows):
    log = tmp_path / "log.csv"
    write_log(log, rows)
    return summary.summarize(summary.read_rows([log]), KEY)


def test_placeholder_when_log_is_empty(tmp_path):
    log = tmp_path / "log.csv"
    write_log(log, [{"participant": "P1", "case": "case-1"}])
    assert summary.read_rows([log]) == []
    doc = summary.markdown(summary.placeholder())
    assert "sessions not yet run" in doc and "case-" not in doc


def test_missing_judgement_is_unscored_not_a_match(tmp_path):
    result = run(tmp_path, [row(case="case-3", decision="reject", reason="bars")])
    case3 = result["per_case"][2]
    assert case3["scored"] == 0 and case3["unscored"] == 1
    assert case3["judgement"] == {"Y": 0, "partial": 0, "N": 0}
    assert case3["decision_only_diagnostic"]["Y"] == 1
    assert result["main_totals"]["unscored"] == 1 and result["main_totals"]["scored"] == 0


def test_guess_without_reason_cannot_score_y(tmp_path):
    with pytest.raises(summary.LogError, match="reason is required"):
        run(tmp_path, [row(case="case-3", reason="")])
    with pytest.raises(summary.LogError, match="supporting reason"):
        run(tmp_path, [row(case="case-3", reason="no reason supplied", facilitator_judgement="Y")])
    result = run(
        tmp_path, [row(case="case-3", reason="No reason supplied", facilitator_judgement="N")]
    )
    assert result["per_case"][2]["judgement"]["N"] == 1


def test_blocked_case_requires_next_step(tmp_path):
    with pytest.raises(summary.LogError, match="next_step"):
        run(tmp_path, [row(case="case-2", facilitator_judgement="Y")])
    result = run(tmp_path, [row(case="case-2", facilitator_judgement="partial")])
    assert result["rows"][0]["decision_only_diagnostic"] == "partial"
    result = run(
        tmp_path,
        [
            row(
                case="case-2",
                next_step="supply dataset",
                numeric_support="na",
                original_execution_support="Y",
                facilitator_judgement="Y",
            )
        ],
    )
    case2 = result["per_case"][1]
    assert case2["judgement"]["Y"] == 1
    assert case2["support_agreement"] == {"numeric_support": 1, "original_execution_support": 1}


def test_counts_warmup_separately_and_records_hints(tmp_path):
    result = run(
        tmp_path,
        [
            row(case="case-1", seconds_to_find="40", facilitator_judgement="Y"),
            row(
                case="case-3",
                seconds_to_find="200",
                decision="unsure",
                facilitator_judgement="Y",
                stuck_point="figure",
                hints_given="1",
                hint_text="move-on prompt",
            ),
            row(
                participant="P2",
                prior_exposure="saw video",
                case="case-3",
                found_evidence="N",
                facilitator_judgement="partial",
            ),
        ],
    )
    assert result["warmup_totals"]["judgement"]["Y"] == 1
    assert result["main_totals"]["scored"] == 2 and result["main_totals"]["hints_given"] == 1
    assert result["per_case"][2]["median_seconds_to_find"] == 200
    assert result["hints"] == [
        {"participant": "P1", "case": "case-3", "hint_text": "move-on prompt"}
    ]
    unaided = result["unaided_subset_totals"]
    assert unaided["scored"] == 2 and unaided["move_on_prompts"] == 1
    doc = summary.markdown(result)
    assert "formative" in doc.lower() and "move-on prompt" in doc and "saw video" in doc
    assert "Unaided cases" not in doc and "may include assisted rows" in doc


def test_substantive_help_is_excluded_from_unaided_subset(tmp_path):
    # Synthetic wording; real case hints stay in the private log.
    hint = "Open the cited output file at the cited line and compare it with the question"
    result = run(
        tmp_path,
        [
            row(
                case="case-3",
                found_evidence="N",
                decision="reject",
                reason="wrong statistic",
                facilitator_judgement="Y",
                hints_given="1",
                hint_text=hint,
            ),
            row(participant="P2", case="case-3", facilitator_judgement="N"),
            row(
                participant="P3",
                case="case-3",
                facilitator_judgement="Y",
                hints_given="2",
                hint_text="move-on prompt; Move-on prompt",
            ),
        ],
    )
    main, unaided = result["main_totals"], result["unaided_subset_totals"]
    assert main["rows"] == 3 and main["judgement"] == {"Y": 2, "partial": 0, "N": 1}
    assert main["rows_with_substantive_help"] == 1 and main["substantive_hints"] == 1
    assert main["move_on_prompts"] == 2
    assert unaided["rows"] == 2 and unaided["judgement"] == {"Y": 1, "partial": 0, "N": 1}
    assert unaided["move_on_prompts"] == 2 and unaided["substantive_hints"] == 0
    doc = summary.markdown(result)
    assert "Main (non-warm-up) cases" in doc and "Unaided subset" in doc
    assert "zero substantive hints" in doc and hint in doc


def test_blank_assistance_is_unknown_not_unaided(tmp_path):
    result = run(
        tmp_path,
        [
            row(case="case-3", facilitator_judgement="Y"),
            row(participant="P2", case="case-3", facilitator_judgement="Y", hints_given=""),
            row(
                participant="P3",
                case="case-3",
                facilitator_judgement="Y",
                hints_given="1",
                hint_text="look again at the table",
            ),
        ],
    )
    main, unaided = result["main_totals"], result["unaided_subset_totals"]
    assert main["assistance"] == {"aided": 1, "unaided": 1, "unknown": 1}
    assert unaided["rows"] == 1
    assert "1 row(s) with substantive help" in result["scope"]
    assert "1 row(s) without an assistance record" in result["scope"]
    assert "no guidance" not in result["scope"]
    with pytest.raises(summary.LogError, match="record hints_given"):
        run(tmp_path, [row(case="case-1", hints_given="", hint_text="move-on prompt")])


def test_hint_entries_must_match_count(tmp_path):
    with pytest.raises(summary.LogError, match="exactly hints_given"):
        run(tmp_path, [row(case="case-1", hints_given="2", hint_text="move-on prompt")])


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"found_evidence": "yes"}, "found_evidence"),
        ({"prior_exposure": ""}, "prior_exposure"),
        ({"seconds_to_find": "-3"}, "nonnegative"),
        ({"seconds_to_find": "nan"}, "finite"),
        ({"found_evidence": "N", "seconds_to_find": "30"}, "blank when evidence"),
        ({"hints_given": "2"}, "hint_text"),
        ({"numeric_support": "maybe"}, "numeric_support"),
    ],
)
def test_rejects_invalid_rows(tmp_path, fields, message):
    with pytest.raises(summary.LogError, match=message):
        run(tmp_path, [row(case="case-1", **fields)])


def test_rejects_duplicates_and_unknown_cases(tmp_path):
    with pytest.raises(summary.LogError, match="duplicate"):
        run(tmp_path, [row(case="case-1"), row(case="case-1")])
    with pytest.raises(summary.LogError, match="unknown case"):
        run(tmp_path, [row(case="case-9")])


def test_stuck_points_are_labelled_as_facilitator_notes(tmp_path):
    result = run(
        tmp_path,
        [row(case="case-3", facilitator_judgement="partial", stuck_point="Scorer note: vague")],
    )
    doc = summary.markdown(result)
    assert "participants' words)" not in doc.replace("participants' words only in quotes)", "")
    assert summary.STUCK_HEADING in doc and "facilitator's notes" in summary.STUCK_HEADING


def test_relabel_renames_participants_everywhere(tmp_path):
    log = tmp_path / "log.csv"
    write_log(log, [row(participant="p1", case="case-3", facilitator_judgement="Y")])
    rows = summary.relabel(summary.read_rows([log]), summary.parse_labels(["p1=W1"]))
    result = summary.summarize(rows, KEY)
    assert [p["participant"] for p in result["per_participant"]] == ["W1"]
    assert "| p1 |" not in summary.markdown(result)
    with pytest.raises(SystemExit):
        summary.parse_labels(["p1"])


def test_regeneration_keeps_hand_written_sections():
    first = summary.merge_doc(None, "# Independent review study\n\ntables v1\n")
    assert first.startswith(summary.GENERATED_BEGIN) and "tables v1" in first
    edited = "# Title\n\nDesign notes.\n\n" + first + "\n## Limitations\n\nSmall n.\n"
    again = summary.merge_doc(edited, "# Independent review study\n\ntables v2\n")
    assert again.startswith("# Title\n\nDesign notes.")
    assert "tables v2" in again and "tables v1" not in again
    assert again.rstrip().endswith("Small n.") and again.count("# Independent review study") == 0


def test_public_output_emits_no_free_text_responses(tmp_path):
    secret_reason, secret_step, secret_note = "PASTED-REASON-123", "STEP-456", "RAW-NOTE-789"
    log = tmp_path / "log.csv"
    columns = [*summary.COLUMNS, "study_round"]
    with log.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow(
            {
                **{c: "" for c in columns},
                **row(case="case-3", reason=secret_reason, next_step=secret_step),
                "stuck_point": secret_note,
                "facilitator_judgement": "partial",
                "study_round": "web-guided",
            }
        )
    rows = summary.read_rows([log])
    rows[0]["log"] = {
        "session": "20990101T000000Z-deadbeef",
        "seconds_on_case": 1.0,
        "found_basis": "key_evidence",
        "tabs_opened": [],
        "checklist_steps": [],
        "trace_opened": False,
    }
    summary.apply_public_notes(rows, {"P1/case-3": "reviewed paraphrase"})
    result = summary.public_summary(summary.summarize_rounds(rows, KEY))
    text = json.dumps(result) + summary.markdown_rounds(result)
    for secret in (secret_reason, secret_step, secret_note, "deadbeef"):
        assert secret not in text
    group = result["rounds"]["web-guided"]
    for out in group["rows"]:
        assert set(out) <= {*summary.PUBLIC_ROW_FIELDS, "reason_given", "next_step_given", "log"}
        assert not {"reason", "next_step", "stuck_point", "hint_text"} & set(out)
        assert "session" not in out.get("log", {})
    assert group["stuck_points"][0]["scorer_note_paraphrase"] == "reviewed paraphrase"
    assert summary.PUBLIC_STUCK_HEADING in text


def test_repeat_participant_is_reported_apart_from_first_exposure(tmp_path):
    log = tmp_path / "log.csv"
    columns = [*summary.COLUMNS, "study_round"]
    repeat = "repeat participant: completed the static pilot earlier"
    entries = [
        ("P1", "none", "pilot-static", "N"),
        ("W1", repeat, "web-guided", "Y"),
        ("W2", "none", "web-guided", "partial"),
    ]
    with log.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for who, exposure, study_round, judgement in entries:
            writer.writerow(
                {
                    **{c: "" for c in columns},
                    **row(participant=who, prior_exposure=exposure, case="case-3"),
                    "facilitator_judgement": judgement,
                    "study_round": study_round,
                }
            )
    result = summary.summarize_rounds(summary.read_rows([log]), KEY)
    web = result["rounds"]["web-guided"]
    assert web["participants"] == 1 and web["main_totals"]["judgement"]["partial"] == 1
    assert web["main_totals"]["judgement"]["Y"] == 0  # the repeat's Y is not a headline count
    assert [r["participant"] for r in web["rows"]] == ["W2"]
    assert web["rows"][0]["first_exposure"] is True
    repeats = result["repeat_participants"]["rounds"]
    assert list(repeats) == ["web-guided"]
    assert [r["participant"] for r in repeats["web-guided"]["rows"]] == ["W1"]
    assert repeats["web-guided"]["rows"][0]["first_exposure"] is False
    assert result["participants"] == 2  # P1 and W2; W1 is P1 again
    doc = summary.markdown_rounds(summary.public_summary(result))
    assert "Repeat participant (not first exposure): web-guided" in doc
    assert "confounded by learning" in doc and "web-guided, first exposure" in doc
    assert summary.public_summary(result)["repeat_participants"]["rounds"]["web-guided"]["public"]
