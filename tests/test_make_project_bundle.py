import importlib.util
import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest

from reproscout.project_import import decode_bundle
from reproscout.tasks import digest
from reproscout.web import Workspace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "make_project_bundle", ROOT / "scripts/make_project_bundle.py"
)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)

SPEC = {
    "task_id": "tiny-project",
    "title": "Tiny project",
    "task_prompt": "Run the original code/main.py and report what it prints.",
    "reproducing": "Execute /code/main.py with Python.",
    "questions": {"q1": "What number does main.py print?"},
    "answer_types": {"q1": "number"},
}


def make_project(tmp_path, spec=None, files=None):
    folder = tmp_path / "project"
    for name, body in (files or {"code/main.py": b"print(42)\n", "data/x.csv": b"1,2\n"}).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(body)
    folder.mkdir(exist_ok=True)
    (folder / "project.json").write_text(json.dumps(spec or SPEC))
    return folder


def test_round_trip_through_decode_bundle_and_workspace_import(tmp_path):
    folder = make_project(tmp_path)
    body, manifest = packager.build(folder)
    decoded, prepared, _ = decode_bundle(body)
    assert decoded == manifest
    assert manifest["image"] == packager.DEFAULT_IMAGE
    assert manifest["split"] == "user_project"
    inventory = {e["path"]: e for e in manifest["input_inventory"]}
    assert list(inventory) == ["code/main.py", "data/x.csv", "REPRODUCING.md"]
    assert inventory["code/main.py"]["sha256"] == digest(b"print(42)\n")
    assert inventory["code/main.py"]["bytes"] == 10
    assert inventory["code/main.py"]["role"] == "author_source"
    assert inventory["data/x.csv"]["role"] == "input_data"
    with tarfile.open(fileobj=io.BytesIO(prepared)) as archive:
        assert archive.extractfile("code/main.py").read() == b"print(42)\n"
        assert archive.extractfile("REPRODUCING.md").read().startswith(b"# Prepared runtime")
    # The real workspace import accepts it.
    workspace = Workspace(tmp_path / "ws")
    result = workspace.import_bundle(body)
    assert workspace.project(result["id"])["questions"] == SPEC["questions"]


def test_output_is_deterministic(tmp_path):
    folder = make_project(tmp_path)
    first, _ = packager.build(folder)
    # Touching mtimes must not change the bytes.
    for path in folder.rglob("*"):
        path.touch()
    second, _ = packager.build(folder)
    assert first == second
    with zipfile.ZipFile(io.BytesIO(first)) as z:
        assert [i.filename for i in z.infolist()] == ["manifest.json", "prepared.tar"]
        assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist())


def test_cli_writes_and_checks(tmp_path, capsys):
    folder = make_project(tmp_path)
    out = tmp_path / "out.zip"
    assert packager.main([str(folder), "--output", str(out)]) == 0
    assert packager.main([str(folder), "--output", str(out), "--check"]) == 0
    out.write_bytes(out.read_bytes() + b"x")
    assert packager.main([str(folder), "--output", str(out), "--check"]) == 1


@pytest.mark.parametrize(
    "path", ["../code/a.py", "/code/a.py", "code/../a.py", "code\\a.py", "code//a.py", "./a"]
)
def test_unsafe_relative_paths_rejected(path):
    with pytest.raises(ValueError, match="Unsafe"):
        packager.safe_relative(path)


def test_symlink_and_odd_names_rejected(tmp_path):
    folder = make_project(tmp_path)
    (folder / "code/link.py").symlink_to(tmp_path / "outside.py")
    with pytest.raises(ValueError, match="Symbolic links"):
        packager.build(folder)
    (folder / "code/link.py").unlink()
    (folder / "code/-flag.py").write_text("x")
    with pytest.raises(ValueError, match="Unsafe"):
        packager.build(folder)


def test_dangling_data_symlink_rejected_but_absent_data_allowed(tmp_path):
    folder = make_project(tmp_path, files={"code/main.py": b"print(42)\n"})
    packager.build(folder)  # data/ is optional
    (folder / "data").symlink_to(tmp_path / "missing-data")
    with pytest.raises(ValueError, match="data/ must be a real directory"):
        packager.build(folder)


def test_executable_bit_preserved_deterministically(tmp_path):
    folder = make_project(
        tmp_path, files={"code/run.sh": b"./helper.sh\n", "code/helper.sh": b"echo 1\n"}
    )
    (folder / "code/helper.sh").chmod(0o750)
    (folder / "code/run.sh").chmod(0o600)
    body, _ = packager.build(folder)
    with zipfile.ZipFile(io.BytesIO(body)) as bundle:
        tar_bytes = bundle.read("prepared.tar")
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as archive:
        modes = {m.name: m.mode for m in archive.getmembers()}
    assert modes["code/helper.sh"] == 0o755
    assert modes["code/run.sh"] == 0o644
    assert modes["REPRODUCING.md"] == 0o644
    decode_bundle(body)


@pytest.mark.parametrize(
    "change, message",
    [
        ({"task_id": "../escape"}, "task_id"),
        ({"answer_types": {"q2": "number"}}, "answer type"),
        ({"answer_types": {"q1": "float"}}, "Answer types"),
        ({"image": "python:3.11"}, "SHA-256"),
        ({"image": "python@sha256:"}, "SHA-256"),
        ({"title": {"text": "x"}}, "title"),
        ({"task_prompt": " "}, "task_prompt"),
        ({"reproducing": ""}, "reproducing"),
        ({"roles": {"code/missing.py": "x"}}, "not packaged"),
    ],
)
def test_invalid_project_json_rejected(tmp_path, change, message):
    folder = make_project(tmp_path, {**SPEC, **change})
    with pytest.raises(ValueError, match=message):
        packager.build(folder)


def test_requires_code_directory(tmp_path):
    folder = make_project(tmp_path, files={"data/x.csv": b"1\n"})
    with pytest.raises(ValueError, match="code/"):
        packager.build(folder)


def test_committed_demo_bundle_is_fresh():
    demo = ROOT / "deliverables/new-project-demo"
    body, manifest = packager.build(demo)
    assert (demo / f"{manifest['task_id']}.zip").read_bytes() == body
    source = next(e for e in manifest["input_inventory"] if e["role"] == "upstream_source")
    assert source["sha256"] == digest((demo / source["path"]).read_bytes())
