"""Build the independent review study pack (formative study, n=1-2).

Copies retained ReproScout reports named in a PRIVATE case specification into neutrally
named case folders, keeps only the files each report links to, verifies every local link
after copying, and writes a participant ZIP. The facilitator key and answer sheet are
written to a private (gitignored) directory; this script contains no case answers.

    uv run python scripts/build_review_study_pack.py \
        --spec private/review-study/case-spec.json --private-out private/review-study
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "deliverables/review-study"
DEFAULT_PRIVATE = ROOT / "private/review-study"
DEFAULT_SPEC = DEFAULT_PRIVATE / "case-spec.json"
ZIP_NAME = "reproscout-review-study-pack.zip"
ZIP_ROOT = "reproscout-review-study"
ZIP_DATE = (2026, 11, 30, 0, 0, 0)
MAX_ZIP_BYTES = 50 * 1024 * 1024
PRIOR_REVIEW_FILES = ("manual-review.json", "review-history.json")
REQUIRED_CASE_FIELDS = ("label", "source", "question_id")

LINK = re.compile(r"""(?:href|src)\s*=\s*(["'])(.*?)\1""", re.IGNORECASE)
EXTERNAL = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
ANCHOR = re.compile(r"""\b(?:id|name)\s*=\s*(["'])(.*?)\1""", re.IGNORECASE)
EXTERNAL_RESOURCE = re.compile(
    r"""<(?:script|img|iframe)[^>]*\bsrc\s*=\s*["'](?:https?:)?//|"""
    r"""<link[^>]*\bhref\s*=\s*["'](?:https?:)?//|@import|url\(\s*["']?(?:https?:)?//""",
    re.IGNORECASE,
)
FORBIDDEN_NAMES = re.compile(
    r"(answers?\.json|\.env|\.eval$|^private/|/private/|raw-log|manual-review|review-history)"
)
SECRETS = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|/Users/[A-Za-z]|BEGIN [A-Z ]*PRIVATE KEY)")


class PackError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_links(page: Path):
    """Yield (raw_url, path_part, fragment) for each local href/src in an HTML page."""
    text = page.read_text(encoding="utf-8", errors="replace")
    for match in LINK.finditer(text):
        url = html.unescape(match.group(2).strip())
        if not url or EXTERNAL.match(url):
            continue
        path_part, _, fragment = url.partition("#")
        path_part = path_part.split("?", 1)[0]
        yield url, unquote(path_part), unquote(fragment)


def anchors(page: Path) -> set[str]:
    return {m.group(2) for m in ANCHOR.finditer(page.read_text(encoding="utf-8", errors="replace"))}


def resolve(page: Path, path_part: str, base: Path) -> Path:
    target = (page.parent / path_part).resolve() if path_part else page.resolve()
    if not target.is_relative_to(base.resolve()):
        raise PackError(f"{page}: link {path_part!r} escapes {base}")
    return target


def verify_links(base: Path) -> int:
    """Check every href/src in every HTML file under base. Returns links checked."""
    checked = 0
    problems = []
    for page in sorted(base.rglob("*.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        if EXTERNAL_RESOURCE.search(text):
            problems.append(f"{page.relative_to(base)}: loads an external resource")
        for url, path_part, fragment in local_links(page):
            checked += 1
            try:
                target = resolve(page, path_part, base)
            except PackError as error:
                problems.append(str(error))
                continue
            if not target.is_file():
                problems.append(f"{page.relative_to(base)}: broken link {url!r}")
            elif fragment and target.suffix == ".html" and fragment not in anchors(target):
                problems.append(f"{page.relative_to(base)}: missing anchor {url!r}")
    if problems:
        raise PackError("Link verification failed:\n  " + "\n  ".join(problems))
    return checked


def link_closure(source: Path) -> list[str]:
    """Files reachable from report.html via local links (following linked HTML pages)."""
    start = source / "report.html"
    if not start.is_file():
        raise PackError(f"{source}: report.html missing")
    seen = {start.resolve()}
    queue = [start]
    while queue:
        page = queue.pop()
        for url, path_part, _ in local_links(page):
            target = resolve(page, path_part, source)
            if not target.is_file():
                raise PackError(f"{page}: source report already has broken link {url!r}")
            if target not in seen:
                seen.add(target)
                if target.suffix == ".html":
                    queue.append(target)
    return sorted(str(p.relative_to(source.resolve())) for p in seen)


def check_public(rel: str, path: Path) -> None:
    if FORBIDDEN_NAMES.search(rel):
        raise PackError(f"refusing to copy private-looking file {rel}")
    if path.suffix in {".html", ".json", ".txt", ".md", ".jsonl"}:
        found = SECRETS.search(path.read_text(encoding="utf-8", errors="replace"))
        if found:
            raise PackError(f"{rel}: contains private-looking text {found.group(0)[:12]!r}")


def strip_prior_review(source: Path, workdir: Path) -> tuple[Path, dict]:
    """Study copy of a workspace report without prior reviewer adjudication.

    The retained run is copied, its manual-review and review-history records are removed,
    and the report is re-rendered with ReproScout's standard renderer. The regenerated
    assessment must equal the original except manual_review=None and review_history=[];
    otherwise evidence or provenance would have changed and the build fails.
    """
    from reproscout.reporting import report

    original_path = source / "review-assessment.json"
    if not original_path.is_file():
        raise PackError(f"{source}: strip_prior_review needs review-assessment.json")
    run = workdir / source.name
    shutil.copytree(source, run)
    removed = []
    for name in PRIOR_REVIEW_FILES:
        if (run / name).exists():
            (run / name).unlink()
            removed.append(name)
    report(run)
    original = json.loads(original_path.read_text())
    regenerated = json.loads((run / "review-assessment.json").read_text())
    expected = {**original, "manual_review": None, "review_history": []}
    if regenerated != expected:
        changed = sorted(
            k for k in expected.keys() | regenerated.keys() if expected.get(k) != regenerated.get(k)
        )
        raise PackError(f"{source}: re-rendered assessment differs beyond review fields: {changed}")
    note = {
        "method": "removed "
        + ", ".join(removed or ["(none present)"])
        + "; re-rendered with reproscout.reporting.report; assessment identical except "
        "manual_review=None and review_history=[]",
        "original_report_sha256": sha256(source / "report.html"),
        "original_assessment_sha256": sha256(original_path),
    }
    return run, note


def case_question(source: Path, qid: str) -> tuple[str, object]:
    """Question text and submitted value exactly as the retained report records them."""
    assessment = source / "review-assessment.json"
    if assessment.is_file():
        record = json.loads(assessment.read_text())["questions"][qid]
        candidate = record.get("candidate")
        return record["question"], None if candidate is None else candidate.get("value")
    manifest = json.loads((source / "manifest.json").read_text())
    submission = json.loads((source / "submission.json").read_text())
    return manifest["questions"][qid], submission.get(qid, {}).get("value")


def case_order(order: dict, seed: int) -> list[str]:
    """first + shuffle (seeded, rejection-sampled to satisfy 'before' pairs) + last."""
    rng = random.Random(seed)
    middle = list(order.get("shuffle", []))
    for _ in range(10_000):
        rng.shuffle(middle)
        if all(
            middle.index(a) < middle.index(b)
            for a, b in order.get("before", [])
            if a in middle and b in middle
        ):
            return [*order.get("first", []), *middle, *order.get("last", [])]
    raise PackError("order constraints cannot be satisfied")


def load_spec(path: Path) -> dict:
    if not path.is_file():
        raise PackError(f"case specification not found: {path} (it is private; see protocol)")
    spec = json.loads(path.read_text())
    labels = [c.get("label") for c in spec.get("cases", [])]
    if len(labels) != len(set(labels)) or not labels:
        raise PackError("case labels must be present and unique")
    for case in spec["cases"]:
        missing = [f for f in REQUIRED_CASE_FIELDS if not case.get(f)]
        if missing:
            raise PackError(f"case {case.get('label')}: missing {missing}")
    ordered = case_order(spec.get("order", {"shuffle": labels}), int(spec.get("seed", 0)))
    if sorted(ordered) != sorted(labels):
        raise PackError("order must mention every case label exactly once")
    return spec


def format_value(value) -> str:
    return json.dumps(value) if not isinstance(value, str) else value


def participant_task(entry: dict) -> str:
    """One uniform, neutral acceptance question for every case."""
    question, value = entry["question"], entry["submitted_value"]
    if value is None:
        stated = f'The report gives no answer to "{question}".'
        target = "the reported outcome"
    else:
        stated = f'The report states that the answer to "{question}" is {format_value(value)}.'
        target = "the stated result"
    return (
        f"{stated} Does this export provide sufficient evidence for {target} as a run of the "
        "supplied original author code and data? Find the evidence, explain any "
        "qualifications, and say what (if anything) should happen next."
    )


def instructions_markdown(cases: list[dict]) -> str:
    lines = [
        "# ReproScout report review: participant instructions",
        "",
        'Thank you for helping. This session tests the reports, not you. "Unsure" is a '
        "valid answer.",
        "",
        "## What you are looking at",
        "",
        "ReproScout runs a scientific paper's original code and data in a sandbox, tries to "
        "answer specific questions about the paper's results, and saves an offline report. Each "
        "report shows the submitted answer (if any), the output it cites, and records of what "
        "ran. An AI agent ran the code; it can be right or wrong, so judge each report on its "
        "own evidence.",
        "",
        "## Rules",
        "",
        "Use only the supplied offline export. Do not search online for the papers, for "
        "ReproScout, or for its repository during the session, and do not use other tools or "
        "assistants. The facilitator will not help you find things.",
        "",
        "## How to open the reports (no internet needed)",
        "",
        "1. Unzip `reproscout-review-study-pack.zip` anywhere.",
        "2. Open `index.html` in a web browser (double-click it). It lists Case 1 to Case "
        f"{len(cases)}.",
        "3. Each case opens its `report.html`. Links inside a report open the retained output "
        "files (text, JSON, or images) from that case's folder. Use the browser's Back button "
        "to return.",
        "",
        "Questions that begin with `fig` were meant to be answered from a figure.",
        "",
        "## Your tasks",
        "",
        "Work through the cases in order. For each case, think aloud, then say: (1) where the "
        "evidence is, (2) accept, reject, or unsure, (3) why, including any qualifications, and "
        f"(4) what should happen next, if anything. Case {len(cases)} is optional if time is "
        "short.",
        "",
    ]
    for entry in cases:
        lines += [f"**{entry['case'].replace('-', ' ').title()}.** {participant_task(entry)}", ""]
    return "\n".join(lines)


def markdown_to_html(markdown: str, title: str) -> str:
    """Tiny renderer for the instruction sheet's limited Markdown subset."""

    def inline(text: str) -> str:
        text = html.escape(text, quote=False)
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)

    body, in_list = [], False
    for line in markdown.splitlines():
        numbered = re.match(r"^\d+\.\s+(.*)", line)
        if in_list and not numbered:
            body.append("</ol>")
            in_list = False
        if line.startswith("## "):
            body.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            body.append(f"<h1>{inline(line[2:])}</h1>")
        elif numbered:
            if not in_list:
                body.append("<ol>")
                in_list = True
            body.append(f"<li>{inline(numbered.group(1))}</li>")
        elif line.strip():
            body.append(f"<p>{inline(line)}</p>")
    if in_list:
        body.append("</ol>")
    style = (
        "body{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:32px auto;"
        "padding:0 16px;color:#172633;background:#fff}code{background:#eef2f5;padding:0 4px}"
        "h1{font-size:26px}h2{font-size:19px;margin-top:28px}"
    )
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{style}</style></head><body>\n"
        + "\n".join(body)
        + "\n</body></html>\n"
    )


def index_html(cases: list[dict]) -> str:
    items = "\n".join(
        f'<li><a href="{c["case"]}/report.html">{c["case"].replace("-", " ").title()}</a>'
        f"{' (optional)' if c['case'] == cases[-1]['case'] else ''}</li>"
        for c in cases
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Review study cases</title><style>body{font:17px/1.5 system-ui,sans-serif;"
        "max-width:640px;margin:40px auto;padding:0 16px;color:#172633;background:#fff}"
        "li{margin:10px 0}</style></head><body><h1>ReproScout review study</h1>"
        '<p>Read the <a href="participant-instructions.html">instructions</a> first, then open '
        f"each case in order.</p><ol>\n{items}\n</ol></body></html>\n"
    )


def answer_sheet(key: dict) -> str:
    lines = [
        "# Facilitator answer sheet (PRIVATE; generated from case-spec.json)",
        "",
        f"Seed {key['seed']}. Order rule: {key['order_rule']}",
        "",
        "| Case | Type | Source run | Expected numeric / original-execution support | "
        "Key evidence | Ground truth | Scoring rubric |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in key["cases"]:
        exp = c.get("expected", {})
        lines.append(
            f"| {c['case']} | {c['label']}. {c.get('role', '')} | `{c['run_id']}` | "
            f"{exp.get('numeric_support', '?')} / {exp.get('original_execution_support', '?')} | "
            f"{'; '.join(c.get('key_evidence', []))} | {c.get('answer', '')} | "
            f"{c.get('rubric', '')}{' Next step required.' if c.get('requires_next_step') else ''} |"
        )
    return "\n".join(lines) + "\n"


def write_zip(pack: Path, destination: Path) -> None:
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in pack.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(f"{ZIP_ROOT}/{path.relative_to(pack).as_posix()}", ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())


def build(root: Path, spec_path: Path, out: Path, private_out: Path) -> dict:
    spec = load_spec(spec_path)
    if private_out.resolve().is_relative_to(out.resolve()):
        raise PackError("private output must not be inside the public output directory")
    by_label = {c["label"]: c for c in spec["cases"]}
    seed = int(spec.get("seed", 0))
    order = spec.get("order", {"shuffle": list(by_label)})
    pack = out / "pack"
    if pack.exists():
        shutil.rmtree(pack)
    pack.mkdir(parents=True)
    private_out.mkdir(parents=True, exist_ok=True)

    entries = []
    with tempfile.TemporaryDirectory() as scratch:
        for number, label in enumerate(case_order(order, seed), start=1):
            case = by_label[label]
            source = root / case["source"]
            name = f"case-{number}"
            question, value = case_question(source, case["question_id"])
            report_text = html.unescape((source / "report.html").read_text(encoding="utf-8"))
            if question not in report_text:
                raise PackError(f"{source}: question text not visible in report.html")
            if value is not None and format_value(value) not in report_text:
                raise PackError(f"{source}: submitted value {value!r} not visible in report.html")
            copy_from, sanitized = source, None
            if case.get("sanitize") == "strip_prior_review":
                copy_from, sanitized = strip_prior_review(source, Path(scratch) / name)
            elif case.get("sanitize"):
                raise PackError(f"case {label}: unknown sanitize mode {case['sanitize']!r}")
            files = {}
            for rel in link_closure(copy_from):
                check_public(rel, copy_from / rel)
                target = pack / name / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(copy_from / rel, target)
                files[rel] = sha256(target)
            entries.append(
                {
                    **{k: v for k, v in case.items() if k not in ("source",)},
                    "case": name,
                    "source_dir": case["source"],
                    "run_id": Path(case["source"]).name,
                    "question": question,
                    "submitted_value": value,
                    "participant_task": "",
                    "study_copy": sanitized,
                    "files": files,
                }
            )

    for entry in entries:
        entry["participant_task"] = participant_task(entry)
    markdown = instructions_markdown(entries)
    rendered = markdown_to_html(markdown, "Review study instructions")
    for directory in (out, pack):
        (directory / "participant-instructions.md").write_text(markdown + "\n")
        (directory / "participant-instructions.html").write_text(rendered)
    (pack / "index.html").write_text(index_html(entries))

    links_checked = verify_links(pack)
    for path in pack.iterdir():
        if path.is_dir() and not re.fullmatch(r"case-\d+", path.name):
            raise PackError(f"non-neutral case folder name {path.name}")

    zip_path = out / ZIP_NAME
    write_zip(pack, zip_path)
    size = zip_path.stat().st_size
    if size > MAX_ZIP_BYTES:
        raise PackError(f"zip is {size} bytes; limit is {MAX_ZIP_BYTES}")
    key = {
        "facilitator_only": True,
        "warning": "Private. Never commit or give to participants.",
        "spec": str(spec_path),
        "seed": seed,
        "order_rule": order.get("rationale", "")
        + f" Computed order: {', '.join(case_order(order, seed))}.",
        "generated_by": "scripts/build_review_study_pack.py",
        "links_checked": links_checked,
        "zip": {"bytes": size, "sha256": sha256(zip_path)},
        "cases": entries,
    }
    (private_out / "case-key.json").write_text(json.dumps(key, indent=2) + "\n")
    (private_out / "answer-sheet.md").write_text(answer_sheet(key))
    return key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--private-out", type=Path, default=DEFAULT_PRIVATE)
    args = parser.parse_args()
    key = build(ROOT, args.spec, args.out, args.private_out)
    print(
        f"{len(key['cases'])} cases; links checked: {key['links_checked']}; "
        f"zip bytes: {key['zip']['bytes']}; private key: {args.private_out / 'case-key.json'}"
    )


if __name__ == "__main__":
    main()
