"""Clean-host end-to-end acceptance over the real local app and its HTTP API.

Intended for a fresh amd64 Linux VM with Docker and Python 3.12 (the documented
deployment target; a GitHub-hosted ``ubuntu-24.04`` runner is one). It follows the
README path: ``uv sync --locked --extra dev``, ``uv run reproscout doctor``,
``uv run reproscout serve``. It then drives the server over loopback HTTP only:
import two example ZIPs, run each through the real controller, save a scripted
(``automated``) question-level review, export each portable report, restart the
server, verify persistence, and link-check every exported report offline.

Every number in the written report is measured during this execution. ``--dry-run``
skips Docker and the model: it imports both ZIPs into a temporary workspace and
reviews/exports/link-checks two retained historical runs instead, so the API and
checking logic can be exercised on a host without Docker.

This script uses only the standard library so that it can run before installation.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {
    "completed": "sklearn-diabetes-ols-102",
    "blocked": "diabetes-external-validation-blocked",
}
# Retained historical runs reused only by --dry-run (no execution happens there).
DRY_RUN_SOURCES = {
    "completed": "reports/actions-runs/20261119T060422381488Z-sklearn-diabetes-ols-102-run-A1",
    "blocked": "reports/workspace-runs/20261119T025816155426Z-capsule-0940461-run-A1",
}
RUN_LIMITS = {"max_model_calls": 10, "wall_time_seconds": 300, "model_budget_usd": 0.10}
REVIEWER = "reproscout-intended-host-acceptance (scripted check)"
TERMINAL_JOB = ("finished", "failed", "cancelled", "interrupted")
REPORT_NAME = "intended-host-acceptance-v11.json"
# Files every exported report must contain; the blocked run must also export blocker.json.
REQUIRED_EXPORT_FILES = (
    "report.html",
    "manifest.json",
    "summary.json",
    "review-assessment.json",
    "artifact-index.json",
    "source-audit.json",
    "execution-ledger.json",
)
# Lines the blocked fixture prints before its failure (see build_blocked_example.py).
BLOCKED_STDOUT_MARKERS = (
    "Internal fit coefficient:",
    "Internal test mean squared error:",
    "Wrote partial result",
)
# The traceback line ReproScout's offline-blocker detector accepts (blockers.py).
BLOCKER_SIGNATURE = re.compile(
    r"^(?:urllib\.error\.)?URLError:.*(?:temporary failure in name resolution"
    r"|network is unreachable)",
    re.IGNORECASE,
)
BLOCKED_SCRIPT = "/code/external_validation.py"
DEFAULT_COUNTING = "native_full_responses_request"
TELEMETRY_FIELDS = ("model_calls", "cost_estimated_usd", "cost_uncached_upper_usd")


class AcceptanceError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def quiet_env() -> dict:
    """Environment for every subprocess except the server: no model credential."""
    env = dict(os.environ)
    env.pop("OPENAI_API_KEY", None)
    return env


def run_command(name, command, evidence: Path, timeout=900, cwd=ROOT, env=None) -> dict:
    """Run a command, retain stdout/stderr, and return measured exit code and duration."""
    started = time.monotonic()
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            env=env if env is not None else quiet_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        code, out, err = result.returncode, result.stdout, result.stderr
    except FileNotFoundError as exc:
        code, out, err = None, "", f"{type(exc).__name__}: {exc}"
    except subprocess.TimeoutExpired as exc:
        code = None
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        err = f"Timed out after {timeout} seconds"
    seconds = round(time.monotonic() - started, 3)
    logs = evidence / "commands"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / f"{name}.stdout.txt").write_text(out or "")
    (logs / f"{name}.stderr.txt").write_text(err or "")
    return {"command": command, "exit_code": code, "seconds": seconds, "stdout": out or ""}


def first_line(record: dict) -> str | None:
    text = (record.get("stdout") or "").strip()
    return text.splitlines()[0].strip() if record.get("exit_code") == 0 and text else None


def host_versions(evidence: Path) -> dict:
    probes = {
        "python_driver": [sys.executable, "--version"],
        "uv": ["uv", "--version"],
        "docker_client": ["docker", "version", "--format", "{{.Client.Version}}"],
        "docker_server": ["docker", "version", "--format", "{{.Server.Version}} {{.Server.Arch}}"],
        "docker_compose": ["docker", "compose", "version", "--short"],
        "node": ["node", "--version"],
        "npm": ["npm", "--version"],
        "git": ["git", "--version"],
    }
    versions = {
        k: first_line(run_command(f"version-{k}", c, evidence, 60)) for k, c in probes.items()
    }
    os_release = {}
    path = Path("/etc/os-release")
    if path.is_file():
        for line in path.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                os_release[key] = value.strip('"')
    return {
        **versions,
        "system": platform.system(),
        "os": os_release.get("PRETTY_NAME") or platform.platform(),
        "kernel": platform.release(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "runner_image_os": os.environ.get("ImageOS"),
        "runner_image_version": os.environ.get("ImageVersion"),
        "runner_os": os.environ.get("RUNNER_OS"),
        "runner_arch": os.environ.get("RUNNER_ARCH"),
    }


# ---------------------------------------------------------------- HTTP client


class Client:
    """Same-origin loopback client, exactly as the browser app talks to the server."""

    def __init__(self, port: int):
        self.port = port
        self.base = f"http://127.0.0.1:{port}"
        self.csrf = None

    def request(self, method, path, body=None, kind="application/json", timeout=60):
        headers = {"Origin": self.base}
        if self.csrf:
            headers["X-ReproScout-CSRF"] = self.csrf
        data = None
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            headers["Content-Type"] = kind
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.status, response.read(), response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read(), exc.headers.get("Content-Type", "")

    def json(self, method, path, body=None, kind="application/json", expect=(200,)):
        status, raw, _ = self.request(method, path, body, kind)
        try:
            value = json.loads(raw or b"null")
        except ValueError:
            value = {"raw": raw[:500].decode(errors="replace")}
        if status not in expect:
            raise AcceptanceError(f"{method} {path} returned HTTP {status}: {value}")
        return value

    def bootstrap(self):
        data = self.json("GET", "/api/bootstrap")
        self.csrf = data["csrf"]
        return data


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    """`uv run reproscout serve` in its own process group, with a retained log."""

    def __init__(self, workspace: Path, log: Path):
        self.workspace, self.log = workspace, log
        self.proc = None
        self.client = None

    def start(self, timeout=240) -> dict:
        port = free_port()
        command = ["uv", "run", "reproscout", "--root", str(self.workspace), "serve"]
        command += ["--port", str(port)]
        started = time.monotonic()
        handle = self.log.open("w")
        # Only the server receives the model credential (it hands it to the worker).
        self.proc = subprocess.Popen(
            command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True
        )
        handle.close()
        self.client = Client(port)
        while time.monotonic() - started < timeout:
            if self.proc.poll() is not None:
                raise AcceptanceError(
                    f"Server exited with {self.proc.returncode}; see {self.log.name}:\n"
                    + self.log.read_text()[-2000:]
                )
            try:
                data = self.client.bootstrap()
                return {
                    "command": command,
                    "port": port,
                    "seconds_to_ready": round(time.monotonic() - started, 3),
                    "version": data.get("version"),
                    "credential_ready": data.get("credential_ready"),
                }
            except (OSError, AcceptanceError):
                time.sleep(0.5)
        self.stop()
        raise AcceptanceError(f"Server did not answer /api/bootstrap within {timeout} s")

    def stop(self) -> dict:
        if not self.proc or self.proc.poll() is not None:
            return {"exit_code": self.proc.returncode if self.proc else None}
        started = time.monotonic()
        method = "SIGINT"
        for sig, wait in ((signal.SIGINT, 30), (signal.SIGTERM, 15), (signal.SIGKILL, 10)):
            try:
                os.killpg(self.proc.pid, sig)
            except ProcessLookupError:
                break
            try:
                self.proc.wait(wait)
                break
            except subprocess.TimeoutExpired:
                method = {signal.SIGINT: "SIGTERM", signal.SIGTERM: "SIGKILL"}.get(sig, method)
        return {
            "exit_code": self.proc.returncode,
            "signal": method,
            "seconds": round(time.monotonic() - started, 3),
        }


# ---------------------------------------------------------------- offline checks


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for key in ("id", "name"):
            if values.get(key):
                self.ids.add(values[key])
        for key in ("href", "src"):
            if values.get(key) is not None:
                self.refs.append(values[key])


def _parse(path: Path) -> _Links:
    parser = _Links()
    parser.feed(path.read_text(errors="replace"))
    return parser


def check_links(root: Path) -> dict:
    """Resolve every local href/src in every HTML file below root, including #anchors."""
    root = root.resolve()
    pages = sorted(root.rglob("*.html"))
    cache, broken = {}, []
    local = external = fragments = 0
    for page in pages:
        for ref in _parse(page).refs:
            parts = urlsplit(ref)
            if parts.scheme or parts.netloc:
                external += 1
                continue
            local += 1
            target = (page.parent / unquote(parts.path)).resolve() if parts.path else page
            where = f"{page.relative_to(root)} -> {ref}"
            if not target.is_relative_to(root):
                broken.append(where + " (escapes export)")
                continue
            if not target.is_file():
                broken.append(where + " (missing)")
                continue
            if parts.fragment and target.suffix == ".html":
                fragments += 1
                if target not in cache:
                    cache[target] = _parse(target).ids
                if unquote(parts.fragment) not in cache[target]:
                    broken.append(where + " (missing anchor)")
    return {
        "html_files": len(pages),
        "local_references": local,
        "external_references": external,
        "anchors_checked": fragments,
        "broken": broken,
    }


def check_citations(run_dir: Path) -> dict:
    """Every cited evidence line opens a retained output in the exported report."""
    assessment = json.loads((run_dir / "review-assessment.json").read_text())
    report_html = (run_dir / "report.html").read_text(errors="replace")
    cited = []
    for qid, item in assessment.get("questions", {}).items():
        for ev in (item.get("candidate") or {}).get("evidence") or []:
            cited.append(("candidate", qid, ev))
    records = assessment.get("review_history", []) + [assessment.get("manual_review") or {}]
    for record in records:
        for qid, item in record.get("questions", {}).items():
            for ev in item.get("evidence") or []:
                cited.append(("review", qid, ev))
    for ev in (assessment.get("blocker") or {}).get("evidence") or []:
        cited.append(("blocker", None, ev))
    problems, opened = [], 0
    for source, qid, ev in cited:
        name = ev.get("artifact", "")
        path = (run_dir / name).resolve()
        label = f"{source}:{qid}:{name}"
        if not path.is_relative_to(run_dir.resolve()) or not path.is_file():
            problems.append(label + " missing from export")
            continue
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif"):
            opened += 1
            continue
        lines = path.read_text(errors="replace").splitlines()
        start, end = ev.get("line_start", 1), ev.get("line_end", ev.get("line_start", 1))
        if not (
            isinstance(start, int) and isinstance(end, int) and 1 <= start <= end <= len(lines)
        ):
            problems.append(f"{label} line range {start}-{end} outside {len(lines)} lines")
            continue
        view = path.with_name(path.name + ".html")
        if not view.is_file() or f"L{start}" not in _parse(view).ids:
            problems.append(f"{label} has no line view anchor L{start}")
            continue
        opened += 1
    partial = assessment.get("partial_artifacts", [])
    unlinked = [p for p in partial if quote(p) + ".html" not in report_html]
    hrefs = set(_parse(run_dir / "report.html").refs)

    def linked(ev):
        name = ev.get("artifact", "")
        if Path(name).suffix.lower() in (".png", ".jpg", ".jpeg", ".gif"):
            return quote(name) in hrefs
        # Each cited line needs its own exact link; another line of the same file is not enough.
        return f"{quote(name)}.html#L{ev.get('line_start')}" in hrefs

    candidate_links = sum(1 for source, _, ev in cited if source == "candidate" and linked(ev))
    return {
        "citations": len(cited),
        "opened": opened,
        "candidate_citations": sum(1 for source, _, _ in cited if source == "candidate"),
        "candidate_citations_linked_from_report": candidate_links,
        "partial_artifacts": len(partial),
        "partial_artifacts_unlinked": unlinked,
        "problems": problems,
    }


def _json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _text(path: Path) -> str:
    try:
        return re.sub(r"\x1b\[[0-9;]*m", "", path.read_text(errors="replace"))
    except OSError:
        return ""


def inventory_by_path(entries) -> dict | None:
    """Map path -> complete entry; None if any path is duplicated or lacks a valid SHA-256."""
    result = {}
    for entry in entries or []:
        path = entry.get("path") if isinstance(entry, dict) else None
        sha = entry.get("sha256") if isinstance(entry, dict) else None
        if not isinstance(path, str) or path in result:
            return None
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            return None
        result[path] = entry
    return result or None


def inspect_export(run_dir: Path, imported_inventory: list, blocked: bool = False) -> dict:
    """Required files, input audit versus the imported inventory, and review coverage."""
    required = REQUIRED_EXPORT_FILES + (("blocker.json",) if blocked else ())
    missing = [name for name in required if not (run_dir / name).is_file()]
    manifest = _json(run_dir / "manifest.json") or {}
    audit = _json(run_dir / "source-audit.json") or {}
    assessment = _json(run_dir / "review-assessment.json") or {}
    expected = inventory_by_path(imported_inventory)
    exported = inventory_by_path(manifest.get("input_inventory"))
    expected_count = len(expected) if expected else 0
    # Import preserves inventory entries verbatim: path, sha256, bytes and role must all match.
    differing = sorted(
        path
        for path in set(expected or {}) | set(exported or {})
        if (expected or {}).get(path) != (exported or {}).get(path)
    )
    questions = sorted(manifest.get("questions") or {})
    review = assessment.get("manual_review") or {}
    reviewed = sorted(set(review.get("questions") or {}) & set(questions))
    return {
        "missing_required_files": missing,
        "inventory_files": expected_count,
        "inventory_valid": expected is not None and exported is not None,
        "inventory_entries_differing": differing,
        "inventory_matches_import": expected is not None and exported is not None and not differing,
        "audit_unchanged": audit.get("unchanged"),
        "audit_checked_files": audit.get("checked_files"),
        "audit_changed_or_missing": audit.get("changed_or_missing"),
        "audit_matches_inventory": audit.get("unchanged") is True
        and audit.get("checked_files") == expected_count > 0
        and audit.get("changed_or_missing") == [],
        "questions": len(questions),
        "reviewed_questions": len(reviewed),
        "review_kind": review.get("reviewer_kind"),
        "review_complete": bool(questions) and reviewed == questions,
    }


def inspect_blocked_execution(
    run_dir: Path, markers=BLOCKED_STDOUT_MARKERS, script=BLOCKED_SCRIPT
) -> dict:
    """Partial stdout and cited stderr must come from the blocker's own failed execution."""
    ledger = _json(run_dir / "execution-ledger.json") or []
    artifacts = _json(run_dir / "artifact-index.json") or {}
    blocker = _json(run_dir / "blocker.json") or {}
    started = {
        e.get("execution_id"): e.get("path")
        for e in ledger
        if e.get("operation") == "execute_author" and e.get("status") == "started"
    }
    failed = sorted(
        e["execution_id"]
        for e in ledger
        if e.get("operation") == "execute_author"
        and e.get("status") == "failed"
        and e.get("execution_id") in started
    )
    target = blocker.get("execution_id")
    target = target if target in failed else None

    def outputs(kind):
        return {
            name: meta
            for name, meta in artifacts.items()
            if target is not None
            and meta.get("kind") == kind
            and meta.get("execution_id") == target
            and meta.get("verified_execution") is False
        }

    stdout = outputs("command_stdout")
    stderr = outputs("command_stderr")
    stdout_text = "\n".join(_text(run_dir / name) for name in sorted(stdout))
    signature = []
    for name in sorted(stderr):
        for number, line in enumerate(_text(run_dir / name).splitlines(), 1):
            if BLOCKER_SIGNATURE.match(line.strip()):
                signature.append({"artifact": name, "line": number})
    on_signature = [
        ev
        for ev in blocker.get("evidence") or []
        if any(
            s["artifact"] == ev.get("artifact") and s["line"] == ev.get("line_start")
            for s in signature
        )
    ]
    return {
        "failed_original_executions": [{"execution_id": i, "path": started[i]} for i in failed],
        "blocker_execution_id": blocker.get("execution_id"),
        "blocker_execution_failed": target is not None,
        "blocker_execution_path": started.get(target),
        "blocker_execution_is_fixture_script": target is not None and started[target] == script,
        "stdout_artifacts": sorted(stdout),
        "stdout_nonempty": bool(stdout_text.strip()),
        "stdout_markers_missing": [m for m in markers if m not in stdout_text],
        "stderr_artifacts": sorted(stderr),
        "stderr_signature_lines": signature,
        "blocker_evidence": len(blocker.get("evidence") or []),
        "blocker_evidence_on_signature": len(on_signature),
    }


def telemetry_valid(run: dict, require_calls: bool = True) -> bool:
    """Usage fields must be measured: present, finite, nonnegative (and calls > 0)."""
    for field in TELEMETRY_FIELDS:
        value = run.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if value != value or value in (float("inf"), float("-inf")) or value < 0:
            return False
    calls = run["model_calls"]
    return isinstance(calls, int) and (calls > 0 or not require_calls)


def _positive(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def safe_extract(body: bytes, destination: Path) -> list[str]:
    names = []
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in info.filename:
                raise AcceptanceError(f"Unsafe export member {info.filename}")
            names.append(info.filename)
        archive.extractall(destination)
    return names


def zip_digest(body: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        return {i.filename: f"{i.CRC:08x}:{i.file_size}" for i in archive.infolist()}


# ---------------------------------------------------------------- review


def _formats(value) -> list[str]:
    if isinstance(value, bool) or value is None:
        return []
    if isinstance(value, (int, float)):
        out = {repr(value), f"{value:g}", f"{value:.2f}"}
        return sorted(out)
    if isinstance(value, list):
        return []
    return [str(value)]


def _failed_stderr(details: dict) -> list[dict]:
    refs = []
    for name, meta in sorted(details.get("artifacts", {}).items()):
        if meta.get("kind") == "command_stderr" and meta.get("verified_execution") is False:
            refs.append({"artifact": name})
    return refs


def scripted_review(details: dict, read_text) -> dict:
    """Build an honestly attributed automated review from API details only.

    ``read_text(artifact)`` returns retained artifact text via the evidence endpoint.
    A candidate is marked ``supported`` only when its cited lines literally contain the
    value; that is a mechanical check, not a semantic judgement.
    """
    assessment = details.get("assessment", {})
    blocker = details.get("blocker") or {}
    questions = {}
    for qid in details.get("manifest", {}).get("questions", {}):
        item = assessment.get("questions", {}).get(qid, {})
        candidate = item.get("candidate") or {}
        evidence = candidate.get("evidence") or []
        value = candidate.get("value")
        if value is not None and evidence:
            cited = []
            for ev in evidence:
                lines = read_text(ev["artifact"]).splitlines()
                cited.extend(lines[ev["line_start"] - 1 : ev["line_end"]])
            found = [f for f in _formats(value) if any(f in line for line in cited)]
            questions[qid] = {
                "support": "supported" if found else "uncertain",
                "evidence": evidence,
                "rationale": (
                    f"Automated string check: cited retained output contains the candidate value "
                    f"{found[0]!r}. Metric, object and unit agreement were not judged by a human."
                    if found
                    else "Automated string check could not find the candidate value in the cited "
                    "lines; human review required."
                ),
            }
            continue
        refs = [dict(ev) for ev in blocker.get("evidence", [])]
        if not refs:
            for ref in _failed_stderr(details):
                lines = read_text(ref["artifact"]).splitlines()
                if lines:
                    refs = [{**ref, "line_start": len(lines), "line_end": len(lines)}]
                    break
        if not refs:
            raise AcceptanceError(f"{qid}: no candidate and no failure evidence to cite")
        reason = blocker.get("reason") or "The original execution failed."
        questions[qid] = {
            "support": "uncertain",
            "evidence": refs,
            "rationale": (
                f"No verified candidate value. {reason} The cited stderr line records the failure; "
                "output printed before it is partial evidence from a failed execution and is not "
                "verified. Automated acceptance check, not human review."
            ),
        }
    return {
        "reviewer": REVIEWER,
        "reviewer_kind": "automated",
        "method": "intended-host acceptance script: literal value-in-citation check only",
        "questions": questions,
    }


# ---------------------------------------------------------------- report


def build_report(m: dict) -> dict:
    """Derive gates and status from measurements only; nothing here is asserted."""
    dry = m.get("mode") == "dry_run"
    runs = m.get("runs", {})
    gates = {}

    def gate(name, value):
        gates[name] = bool(value)

    gate("install_succeeded", (m.get("install") or {}).get("exit_code") == 0)
    doctor = (m.get("doctor") or {}).get("parsed") or {}
    gate("doctor_succeeded", (m.get("doctor") or {}).get("exit_code") == 0)
    if not dry:
        gate("doctor_docker_ok", (doctor.get("docker") or {}).get("ok"))
        gate("doctor_compose_ok", (doctor.get("compose") or {}).get("ok"))
        gate("image_pulled", (m.get("image") or {}).get("exit_code") == 0)
    if "tests" in m:
        gate("tests_passed", (m["tests"] or {}).get("exit_code") == 0)
    for label in EXAMPLES:
        r = runs.get(label) or {}
        gate(f"{label}_imported", (r.get("import") or {}).get("status") == 201)
        if not dry:
            gate(f"{label}_job_finished", r.get("job_status") == "finished")
            gate(f"{label}_inputs_unchanged", r.get("source_audit_unchanged") is True)
            gate(f"{label}_no_infrastructure_failure", r.get("infrastructure_failure") is False)
            gate(f"{label}_telemetry_valid", telemetry_valid(r))
        gate(f"{label}_review_saved", (r.get("review") or {}).get("status") == 201)
        contents = r.get("export_contents") or {}
        gate(
            f"{label}_export_required_files",
            bool(contents) and contents.get("missing_required_files") == [],
        )
        gate(f"{label}_export_inventory_matches_import", contents.get("inventory_matches_import"))
        gate(f"{label}_export_audit_matches_inventory", contents.get("audit_matches_inventory"))
        gate(
            f"{label}_review_covers_all_questions",
            contents.get("review_complete") and contents.get("review_kind") == "automated",
        )
        links = r.get("links") or {}
        gate(
            f"{label}_report_links_resolve",
            _positive(links.get("html_files"))
            and _positive(links.get("local_references"))
            and links.get("broken") == [],
        )
        cites = r.get("citations") or {}
        gate(
            f"{label}_citations_open",
            _positive(cites.get("citations"))
            and cites.get("opened") == cites.get("citations")
            and cites.get("problems") == []
            and cites.get("partial_artifacts_unlinked") == [],
        )
    if not dry:
        done = runs.get("completed") or {}
        gate("completed_outcome_completed", done.get("outcome") == "completed")
        done_cites = done.get("citations") or {}
        gate(
            "completed_candidate_citations_linked",
            _positive(done_cites.get("candidate_citations"))
            and done_cites.get("candidate_citations_linked_from_report")
            == done_cites.get("candidate_citations"),
        )
        blocked = runs.get("blocked") or {}
        gate("blocked_outcome_blocked", blocked.get("outcome") == "blocked")
        gate("blocked_has_failed_execution", (blocked.get("executions") or {}).get("failed", 0) > 0)
        gate("blocked_blocker_record", bool((blocked.get("blocker") or {}).get("next_action")))
        gate("blocked_partial_evidence", (blocked.get("partial_artifacts") or 0) > 0)
        gate("blocked_export_has_blocker", (blocked.get("export") or {}).get("has_blocker_json"))
        evidence = blocked.get("blocked_evidence") or {}
        gate(
            "blocked_failed_original_execution",
            evidence.get("blocker_execution_failed") is True
            and evidence.get("blocker_execution_is_fixture_script") is True,
        )
        gate(
            "blocked_partial_stdout_retained",
            evidence.get("stdout_nonempty") is True
            and bool(evidence.get("stdout_artifacts"))
            and evidence.get("stdout_markers_missing") == [],
        )
        gate(
            "blocked_stderr_signature_retained",
            bool(evidence.get("stderr_signature_lines"))
            and evidence.get("blocker_execution_failed") is True
            and _positive(evidence.get("blocker_evidence"))
            and evidence.get("blocker_evidence_on_signature") == evidence.get("blocker_evidence"),
        )
    persistence = m.get("persistence") or {}
    gate("restart_persistence", persistence.get("all_persisted"))
    failures = list(m.get("errors", [])) + [k for k, ok in gates.items() if not ok]
    # Unknown usage stays null; a missing measurement is never reported as zero.
    measured = [runs.get(label) or {} for label in EXAMPLES]
    totals = None
    if not dry and all(telemetry_valid(r) for r in measured):
        totals = {
            "model_calls": sum(r["model_calls"] for r in measured),
            "cost_estimated_usd": round(sum(r["cost_estimated_usd"] for r in measured), 8),
            "cost_uncached_upper_usd": round(
                sum(r["cost_uncached_upper_usd"] for r in measured), 8
            ),
        }
    return {
        "schema_version": "1.0",
        "purpose": "Clean-host end-to-end installation, execution, review and export acceptance",
        "mode": m.get("mode"),
        "status": "passed" if gates and not failures else "failed",
        "failures": failures,
        "gates": gates,
        "scope": {
            "host": host_scope(m.get("host")),
            "reviews": "Scripted automated reviews (reviewer_kind=automated); not independent "
            "human validation of scientific correctness.",
            "blocked_example": "Acceptance fixture authored for ReproScout; its blocker is "
            "intentional and documented.",
            "dry_run": "No Docker, no model, historical runs stand in for executions."
            if dry
            else None,
        },
        "github": m.get("github"),
        "commit": m.get("commit"),
        "started_at_utc": m.get("started_at_utc"),
        "finished_at_utc": m.get("finished_at_utc"),
        "total_seconds": m.get("total_seconds"),
        "host": m.get("host"),
        "install": _strip(m.get("install")),
        "doctor": {**_strip(m.get("doctor")), "parsed": doctor} if m.get("doctor") else None,
        "tests": _strip(m.get("tests")),
        "frontend": m.get("frontend"),
        "image": _strip(m.get("image")),
        "fixture_probe": m.get("fixture_probe"),
        "provider": m.get("provider"),
        "tiktoken_prewarm": m.get("tiktoken_prewarm"),
        "server_starts": m.get("server_starts", []),
        "server_stops": m.get("server_stops", []),
        "runs": runs,
        "persistence": persistence,
        "totals": totals,
    }


def host_scope(host) -> str:
    """Describe the measured driver host; never claim the documented target without evidence."""
    tail = "; not the public hosted service and not a reliability study."
    host = host or {}
    system, machine = host.get("system"), (host.get("machine") or "").lower()
    if system == "Linux" and machine in {"x86_64", "amd64"}:
        return "Fresh documented-target VM (amd64 Linux, Docker, Python 3.12)" + tail
    if not system and not machine:
        return "Driver host not recorded" + tail
    return (
        f"NOT the documented deployment target: driver host {system or 'unknown'} "
        f"{machine or 'unknown'} ({host.get('os') or 'unknown OS'}), Docker server "
        f"{host.get('docker_server') or 'unknown'}; amd64 containers may run under "
        "emulation" + tail
    )


def _strip(record):
    if not record:
        return record
    return {k: v for k, v in record.items() if k != "stdout"}


# ---------------------------------------------------------------- workflow


def doctor(evidence: Path) -> dict:
    record = run_command("doctor", ["uv", "run", "reproscout", "doctor"], evidence, 120)
    try:
        record["parsed"] = json.loads(record["stdout"])
    except ValueError:
        record["parsed"] = None
    return record


def pytest_counts(record: dict) -> dict:
    text = record.get("stdout", "")
    counts = {}
    for number, word in re.findall(r"(\d+) (passed|failed|errors?|skipped)", text):
        counts[word.rstrip("s") if word.startswith("error") else word] = int(number)
    return counts


def frontend_check(evidence: Path, scratch: Path) -> dict:
    """Informational: does the committed static bundle rebuild identically from the lockfile?"""
    install = run_command("npm-ci", ["npm", "ci", "--prefix", "frontend"], evidence, 600)
    result = {"npm_ci_exit_code": install["exit_code"], "npm_ci_seconds": install["seconds"]}
    if install["exit_code"] != 0:
        return {**result, "rebuild_matches_committed": None}
    out = scratch / "frontend-build"
    build = run_command(
        "npm-build",
        ["npm", "--prefix", "frontend", "run", "build", "--", "--outDir", str(out)],
        evidence,
        600,
    )
    result.update(build_exit_code=build["exit_code"], build_seconds=build["seconds"])
    if build["exit_code"] != 0:
        return {**result, "rebuild_matches_committed": None}
    committed = ROOT / "src/reproscout/static"

    def hashes(base):
        return {
            str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in base.rglob("*")
            if p.is_file()
        }

    built, current = hashes(out), hashes(committed)
    differing = sorted(k for k in set(built) | set(current) if built.get(k) != current.get(k))
    return {**result, "rebuild_matches_committed": not differing, "differing_files": differing}


def fixture_probe(evidence: Path, image: str, scratch: Path) -> dict:
    """Informational, no model: run the blocked fixture once in the pinned image offline.

    Separates registry/runtime/DNS behaviour from the paid controller run and retains the
    exact stderr wording. This CI-only probe mounts the fixture code read-only; the product
    sandbox itself never uses host mounts.
    """
    import tarfile

    folder = scratch / "probe"
    with zipfile.ZipFile(ROOT / "deliverables" / f"{EXAMPLES['blocked']}.zip") as archive:
        prepared = archive.read("prepared.tar")
    with tarfile.open(fileobj=io.BytesIO(prepared)) as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.startswith("code/"):
                target = folder / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(member).read())
    command = ["docker", "run", "--rm", "--platform", "linux/amd64", "--network", "none"]
    command += ["--cap-drop", "ALL", "--security-opt", "no-new-privileges:true"]
    # Same resource limits and environment as the product sandbox (sandbox.py).
    command += ["--init", "--pids-limit", "128", "--memory", "2g", "--cpus", "2"]
    for setting in ("OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1", "PYTHONIOENCODING=utf-8"):
        command += ["-e", setting]
    command += ["-v", f"{folder / 'code'}:/code:ro", "--tmpfs", "/results", "--tmpfs", "/data"]
    command += ["-w", "/code", image, "python", "/code/external_validation.py"]
    record = run_command("fixture-probe", command, evidence, 180)
    stderr = (evidence / "commands/fixture-probe.stderr.txt").read_text(errors="replace")
    return {
        "exit_code": record["exit_code"],
        "seconds": record["seconds"],
        "stdout_markers_missing": [m for m in BLOCKED_STDOUT_MARKERS if m not in record["stdout"]],
        "stderr_signature_lines": [
            line.strip() for line in stderr.splitlines() if BLOCKER_SIGNATURE.match(line.strip())
        ],
        "gating": False,
    }


def provider_config() -> dict:
    """Non-secret provider settings inherited by the server and controller (never the key)."""
    base = os.environ.get("OPENAI_BASE_URL")
    model = None
    try:
        model = json.loads((ROOT / "configs/pilot.json").read_text()).get("model")
    except (OSError, ValueError):
        pass
    return {
        "base_url_host": urlsplit(base).hostname if base else None,
        "base_url_default": not base,
        "request_counting": os.environ.get("REPROSCOUT_REQUEST_COUNTING") or DEFAULT_COUNTING,
        "request_counting_explicit": bool(os.environ.get("REPROSCOUT_REQUEST_COUNTING")),
        "model": model,
        "cost_basis": "OpenAI list price from configs/pilot.json; provider billing may differ",
        "credential_present": bool(os.environ.get("OPENAI_API_KEY")),
    }


def prewarm_tiktoken(evidence: Path, scratch: Path) -> dict:
    """Host-side: fetch the o200k_base encoding before the server starts.

    The local conservative estimate needs it; the offline author sandbox never does.
    The cache directory is exported to the server and lives only for this run.
    """
    if not os.environ.get("TIKTOKEN_CACHE_DIR"):
        base = Path(os.environ.get("RUNNER_TEMP") or scratch)
        os.environ["TIKTOKEN_CACHE_DIR"] = str(base / "tiktoken-cache")
    cache = Path(os.environ["TIKTOKEN_CACHE_DIR"])
    cache.mkdir(parents=True, exist_ok=True)
    code = "import tiktoken; e = tiktoken.get_encoding('o200k_base'); print(e.name, e.n_vocab)"
    record = run_command("tiktoken-prewarm", ["uv", "run", "python", "-c", code], evidence, 180)
    return {
        "exit_code": record["exit_code"],
        "seconds": record["seconds"],
        "encoding": first_line(record),
        "cache_files": len([p for p in cache.iterdir() if p.is_file()]),
        "cache_dir_under_runner_temp": bool(os.environ.get("RUNNER_TEMP"))
        and cache.resolve().is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()),
    }


def wait_for_job(client: Client, job_id: str, timeout: int) -> dict:
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        jobs = client.json("GET", "/api/runs")["jobs"]
        job = next((j for j in jobs if j.get("id") == job_id), None)
        if job and job.get("status") in TERMINAL_JOB:
            return job
        time.sleep(3)
    raise AcceptanceError(f"Job {job_id} did not finish within {timeout} s")


def import_example(client: Client, label: str) -> dict:
    body = (ROOT / "deliverables" / f"{EXAMPLES[label]}.zip").read_bytes()
    started = time.monotonic()
    status, raw, _ = client.request(
        "POST", "/api/projects/import", body, kind="application/zip", timeout=120
    )
    value = json.loads(raw or b"{}")
    record = {
        "status": status,
        "seconds": round(time.monotonic() - started, 3),
        "bundle_sha256": hashlib.sha256(body).hexdigest(),
        "project_id": value.get("id"),
        "input_files": value.get("input_files"),
    }
    if status != 201:
        record["error"] = value.get("error")
        raise AcceptanceError(f"Import of {label} returned HTTP {status}: {value}")
    return record


def execute_example(client: Client, project_id: str, evidence: Path, workspace: Path) -> dict:
    started = time.monotonic()
    job = client.json("POST", "/api/runs", {"project_id": project_id, **RUN_LIMITS}, expect=(201,))
    job = wait_for_job(client, job["id"], RUN_LIMITS["wall_time_seconds"] + 240)
    seconds = round(time.monotonic() - started, 3)
    log = workspace / ".reproscout/jobs" / job["id"] / "worker.log"
    if log.is_file():
        shutil.copy(log, evidence / f"worker-{project_id}.log")
    return {
        "job_id": job["id"],
        "job_status": job["status"],
        "run_id": job.get("run_id"),
        "job_error": job.get("error"),
        "launch_to_terminal_seconds": seconds,
    }


def describe_run(client: Client, run_id: str) -> dict:
    details = client.json("GET", f"/api/runs/{quote(run_id)}")
    summary, assessment = details.get("summary", {}), details.get("assessment", {})
    blocker = details.get("blocker")
    execution = assessment.get("execution", {})
    return {
        "details": details,
        "measured": {
            "run_id": run_id,
            "outcome": assessment.get("outcome"),
            "controller_seconds": summary.get("seconds"),
            "model": summary.get("model"),
            "model_calls": summary.get("model_calls"),
            "cost_estimated_usd": summary.get("cost_estimated_usd"),
            "cost_uncached_upper_usd": summary.get("cost_uncached_upper_usd"),
            "sample_status": summary.get("status"),
            "infrastructure_failure": summary.get("infrastructure_failure"),
            "source_audit_unchanged": details.get("source_audit", {}).get("unchanged"),
            "source_files_checked": details.get("source_audit", {}).get("checked_files"),
            "executions": {
                "succeeded": execution.get("succeeded"),
                "failed": execution.get("failed"),
            },
            "answers": {
                qid: (q.get("candidate") or {}).get("value")
                for qid, q in assessment.get("questions", {}).items()
            },
            "partial_artifacts": len(assessment.get("partial_artifacts", [])),
            "blocker": {k: blocker.get(k) for k in ("kind", "reason", "next_action", "evidence")}
            if blocker
            else None,
        },
    }


def review_run(client: Client, run_id: str, details: dict) -> dict:
    def read_text(artifact):
        data = client.json("GET", f"/api/runs/{quote(run_id)}/evidence?artifact={quote(artifact)}")
        return data["text"]

    record = scripted_review(details, read_text)
    status, raw, _ = client.request("POST", f"/api/runs/{quote(run_id)}/review", record)
    value = json.loads(raw or b"{}")
    return {
        "status": status,
        "version": value.get("version"),
        "error": value.get("error"),
        "reviewer_kind": record["reviewer_kind"],
        "decisions": {q: v["support"] for q, v in record["questions"].items()},
    }


def imported_inventory(label: str) -> list:
    with zipfile.ZipFile(ROOT / "deliverables" / f"{EXAMPLES[label]}.zip") as archive:
        return json.loads(archive.read("manifest.json")).get("input_inventory") or []


def export_run(
    client: Client, run_id: str, label: str, evidence: Path, inventory=None, blocked=False
) -> dict:
    status, body, kind = client.request("GET", f"/api/runs/{quote(run_id)}/export", timeout=120)
    if status != 200 or "zip" not in kind:
        raise AcceptanceError(f"Export of {run_id} returned HTTP {status}")
    exports = evidence / "exports"
    exports.mkdir(parents=True, exist_ok=True)
    (exports / f"{label}.zip").write_bytes(body)
    target = exports / label
    shutil.rmtree(target, ignore_errors=True)
    names = safe_extract(body, target)
    run_dir = target / run_id
    return {
        "export": {
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "files": len(names),
            "has_blocker_json": f"{run_id}/blocker.json" in names,
            "has_source_audit": f"{run_id}/source-audit.json" in names,
            "has_execution_ledger": f"{run_id}/execution-ledger.json" in names,
        },
        "export_contents": inspect_export(run_dir, inventory or [], blocked),
        "links": check_links(target),
        "citations": check_citations(run_dir),
        "zip_digest": zip_digest(body),
        **({"blocked_evidence": inspect_blocked_execution(run_dir)} if blocked else {}),
    }


def stage_dry_run(workspace: Path) -> dict:
    mapping = {}
    for label, source in DRY_RUN_SOURCES.items():
        src = ROOT / source
        dst = workspace / "reports/workspace-runs" / src.name
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("manual-review.json"))
        mapping[label] = src.name
    return mapping


def git_commit() -> str | None:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--evidence", type=Path, default=ROOT / "actions-evidence")
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / REPORT_NAME)
    parser.add_argument("--dry-run", action="store_true", help="no Docker or model calls")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--frontend-check", action="store_true", help="npm ci + rebuild compare")
    args = parser.parse_args(argv)
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="reproscout-acceptance-"))
    started = time.monotonic()
    m = {
        "mode": "dry_run" if args.dry_run else "intended_host",
        "started_at_utc": utc_now(),
        "commit": git_commit(),
        "github": {
            k: os.environ.get(v)
            for k, v in {
                "run_id": "GITHUB_RUN_ID",
                "run_attempt": "GITHUB_RUN_ATTEMPT",
                "workflow": "GITHUB_WORKFLOW",
                "ref": "GITHUB_REF",
                "repository": "GITHUB_REPOSITORY",
            }.items()
        },
        "runs": {label: {"project": EXAMPLES[label]} for label in EXAMPLES},
        "server_starts": [],
        "server_stops": [],
        "errors": [],
    }
    server = None
    try:
        if not args.dry_run and not os.environ.get("OPENAI_API_KEY"):
            raise AcceptanceError(
                "OPENAI_API_KEY is not set. The intended-host run executes the real controller; "
                "use --dry-run on hosts without Docker or a credential."
            )
        m["host"] = host_versions(evidence)
        m["install"] = run_command(
            "uv-sync", ["uv", "sync", "--locked", "--extra", "dev"], evidence, 900
        )
        if m["install"]["exit_code"] != 0:
            raise AcceptanceError("uv sync --locked --extra dev failed; see commands/uv-sync.*")
        m["host"]["python_project"] = first_line(
            run_command("version-python-project", ["uv", "run", "python", "--version"], evidence)
        )
        m["doctor"] = doctor(evidence)
        if not args.dry_run:
            parsed = m["doctor"].get("parsed") or {}
            if not (parsed.get("docker") or {}).get("ok"):
                raise AcceptanceError("reproscout doctor reports Docker unavailable")
        if not args.skip_tests:
            tests = run_command("pytest", ["uv", "run", "pytest", "-q"], evidence, 900)
            m["tests"] = {**tests, "counts": pytest_counts(tests)}
        if args.frontend_check:
            m["frontend"] = frontend_check(evidence, scratch)
        else:
            m["frontend"] = {
                "note": "Not rebuilt; the server serves the committed src/reproscout/static bundle."
            }

        if args.dry_run:
            workspace = scratch / "workspace"
            workspace.mkdir()
            stand_ins = stage_dry_run(workspace)
        else:
            workspace = ROOT
            images = {
                json.loads((ROOT / f"manifests/import-examples/{p}.json").read_text())["image"]
                for p in EXAMPLES.values()
            }
            if len(images) != 1:
                raise AcceptanceError("Examples must share one pinned image")
            image = images.pop()
            m["image"] = {
                "reference": image,
                **run_command(
                    "docker-pull",
                    ["docker", "pull", "--platform", "linux/amd64", image],
                    evidence,
                    600,
                ),
            }
            if m["image"]["exit_code"] != 0:
                raise AcceptanceError("Pinned image pull failed; see commands/docker-pull.*")
            m["fixture_probe"] = fixture_probe(evidence, image, scratch)

        m["provider"] = provider_config()
        if m["provider"]["request_counting"] != DEFAULT_COUNTING:
            m["tiktoken_prewarm"] = prewarm_tiktoken(evidence, scratch)
            if m["tiktoken_prewarm"]["exit_code"] != 0:
                raise AcceptanceError("tiktoken o200k_base prewarm failed; see commands/")

        server = Server(workspace, evidence / "server-1.log")
        m["server_starts"].append(server.start())
        client = server.client
        for label in EXAMPLES:
            run = m["runs"][label]
            run["import"] = import_example(client, label)
            if args.dry_run:
                run["run_id"] = stand_ins[label]
                run["stand_in_for_execution"] = DRY_RUN_SOURCES[label]
            else:
                run.update(
                    execute_example(client, run["import"]["project_id"], evidence, workspace)
                )
                if not run.get("run_id"):
                    raise AcceptanceError(f"{label} job produced no run: {run.get('job_error')}")
            described = describe_run(client, run["run_id"])
            run.update(described["measured"])
            run["review"] = review_run(client, run["run_id"], described["details"])
            if args.dry_run:
                # Stand-ins carry their own inventories; the fixture checks need real runs.
                source = ROOT / DRY_RUN_SOURCES[label] / "manifest.json"
                inventory = json.loads(source.read_text()).get("input_inventory") or []
                exported = export_run(client, run["run_id"], label, evidence, inventory)
            else:
                exported = export_run(
                    client,
                    run["run_id"],
                    label,
                    evidence,
                    imported_inventory(label),
                    blocked=label == "blocked",
                )
            run["export_digest_before_restart"] = exported.pop("zip_digest")
            run.update(exported)
            run["reviewed_questions_before_restart"] = next(
                r["reviewed"]
                for r in client.json("GET", "/api/runs")["runs"]
                if r["id"] == run["run_id"]
            )
        m["server_stops"].append(server.stop())

        server = Server(workspace, evidence / "server-2.log")
        m["server_starts"].append(server.start())
        client = server.client
        listed = {r["id"]: r for r in client.json("GET", "/api/runs")["runs"]}
        projects = {p["id"] for p in client.bootstrap()["projects"]}
        checks = {}
        for label, run in m["runs"].items():
            row = listed.get(run["run_id"]) or {}
            details = client.json("GET", f"/api/runs/{quote(run['run_id'])}")
            reviewers = [r.get("reviewer") for r in details.get("reviews", []) if r]
            status, body, _ = client.request(
                "GET", f"/api/runs/{quote(run['run_id'])}/export", timeout=120
            )
            same_export = status == 200 and zip_digest(body) == run.pop(
                "export_digest_before_restart"
            )
            checks[label] = {
                "project_listed": run["import"]["project_id"] in projects,
                "run_listed": bool(row),
                "outcome_unchanged": row.get("outcome") == run.get("outcome"),
                "reviewed_questions": row.get("reviewed"),
                "reviewed_unchanged": row.get("reviewed")
                == run.pop("reviewed_questions_before_restart"),
                "review_attributed": REVIEWER in reviewers,
                "export_identical": same_export,
            }
        m["persistence"] = {
            "checks": checks,
            "all_persisted": all(
                all(v for k, v in c.items() if k != "reviewed_questions") for c in checks.values()
            ),
        }
        m["server_stops"].append(server.stop())
        server = None
    except Exception as exc:
        m["errors"].append(f"{type(exc).__name__}: {exc}")
    finally:
        if server:
            m["server_stops"].append(server.stop())
        m["finished_at_utc"] = utc_now()
        m["total_seconds"] = round(time.monotonic() - started, 3)
        report = build_report(m)
        text = json.dumps(report, indent=2) + "\n"
        (evidence / REPORT_NAME).write_text(text)
        if not args.dry_run:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(text)
        shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps({"status": report["status"], "failures": report["failures"]}, indent=2))
    if report["status"] != "passed":
        print(f"ACCEPTANCE FAILED; evidence retained in {evidence}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
