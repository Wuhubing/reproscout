"""Package a small project folder as a ReproScout import ZIP.

The project folder holds ``project.json`` (task metadata and questions), ``code/``
(the author's scripts, README and license, copied byte for byte) and an optional
``data/`` directory. The output ZIP contains exactly ``manifest.json`` and
``prepared.tar``, is byte-identical across runs for the same inputs, and is
checked with the import endpoint's own ``decode_bundle`` before it is written.

    uv run python scripts/make_project_bundle.py path/to/project
    uv run python scripts/make_project_bundle.py path/to/project --output out.zip
    uv run python scripts/make_project_bundle.py path/to/project --check

See docs/bring-your-own-project.md for the ``project.json`` format.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

# Pinned runtime shared by the bundled import examples: scikit-learn 1.0.2,
# numpy 1.21.5, scipy 1.7.3, matplotlib 3.5.1.
PINNED_IMAGE = re.compile(r"[^\s@]+@sha256:[0-9a-f]{64}")
DEFAULT_IMAGE = (
    "registry.codeocean.com/published/9765eb0c-6e64-461f-9572-d83aa926b865"
    "@sha256:d9941a888badf522e9e605c0afdab854eddbcfe74e8f76b150682541a135f2c4"
)
ANSWER_TYPES = ("number", "string", "number_list")
INPUT_DIRS = ("code", "data")
SAFE_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]*")
TASK_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,180}")
# Copied verbatim into the manifest when present in project.json.
OPTIONAL_FIELDS = (
    "source_repository",
    "source_commit",
    "source_path",
    "source_license",
    "preparation_note",
)
SKIP_NAMES = {".DS_Store", "__pycache__", ".git", ".ipynb_checkpoints"}


def default_role(path: str) -> str:
    name = PurePosixPath(path).name.upper()
    if path == "REPRODUCING.md":
        return "preparation_metadata"
    if name.startswith(("LICENSE", "LICENCE", "COPYING")):
        return "license"
    return "input_data" if path.startswith("data/") else "author_source"


def safe_relative(path: str) -> str:
    """Return ``path`` unchanged if it is a plain relative POSIX path, else raise."""
    pure = PurePosixPath(path)
    if (
        not path
        or "\\" in path
        or pure.is_absolute()
        or pure.as_posix() != path
        or any(part in ("", ".", "..") or not SAFE_PART.fullmatch(part) for part in pure.parts)
    ):
        raise ValueError(f"Unsafe input path: {path!r}")
    return path


def collect_inputs(folder: Path, executable: set[str] | None = None) -> dict[str, bytes]:
    """Read every regular file under code/ and data/, sorted by archive path.

    When ``executable`` is given, archive paths of files with any execute bit are added to it.
    """
    if not (folder / "code").is_dir():
        raise ValueError(f"{folder} must contain a code/ directory")
    files: dict[str, bytes] = {}
    for top in INPUT_DIRS:
        base = folder / top
        if base.is_symlink():
            raise ValueError(f"{top}/ must be a real directory")
        if not base.exists():
            continue
        if not base.is_dir():
            raise ValueError(f"{top}/ must be a real directory")
        for path in sorted(base.rglob("*")):
            relative = path.relative_to(folder)
            if any(part in SKIP_NAMES for part in relative.parts):
                continue
            if path.is_symlink():
                raise ValueError(f"Symbolic links are not packaged: {relative.as_posix()}")
            if path.is_dir():
                continue
            if not path.is_file():
                raise ValueError(f"Only regular files are packaged: {relative.as_posix()}")
            name = safe_relative(relative.as_posix())
            files[name] = path.read_bytes()
            if executable is not None and path.stat().st_mode & 0o111:
                executable.add(name)
    if not any(name.startswith("code/") for name in files):
        raise ValueError("code/ contains no files")
    return dict(sorted(files.items()))


def reproducing_text(spec: dict) -> bytes:
    text = spec.get("reproducing") or spec.get("run_instructions")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("project.json needs 'reproducing' (or 'run_instructions') text")
    if not text.lstrip().startswith("#"):
        text = "# Prepared runtime\n\n" + text.strip()
    return (text.strip() + "\n").encode()


def check_spec(spec: dict) -> None:
    for key in ("task_id", "title", "task_prompt", "questions", "answer_types"):
        if key not in spec:
            raise ValueError(f"project.json is missing {key!r}")
    if not isinstance(spec["task_id"], str) or not TASK_ID.fullmatch(spec["task_id"]):
        raise ValueError("task_id must be letters, digits, '.', '_' or '-' (max 181 characters)")
    questions, types = spec["questions"], spec["answer_types"]
    if not isinstance(questions, dict) or not 1 <= len(questions) <= 30:
        raise ValueError("Supply 1–30 questions as {q1: '...', ...}")
    if not isinstance(types, dict) or set(questions) != set(types):
        raise ValueError("Every question needs exactly one answer type")
    if any(t not in ANSWER_TYPES for t in types.values()):
        raise ValueError(f"Answer types must be one of {', '.join(ANSWER_TYPES)}")
    if any(not isinstance(q, str) or not q.strip() or len(q) > 4000 for q in questions.values()):
        raise ValueError("Questions must contain 1–4,000 characters")
    for key in ("title", "task_prompt"):
        if not isinstance(spec[key], str) or not spec[key].strip():
            raise ValueError(f"{key} must be non-empty text")
    image = spec.get("image", DEFAULT_IMAGE)
    if not isinstance(image, str) or not PINNED_IMAGE.fullmatch(image):
        raise ValueError("image must be pinned by SHA-256 digest (name@sha256:<64 hex digits>)")
    if not isinstance(spec.get("roles", {}), dict):
        raise ValueError("roles must map archive paths to role names")


def prepared_tar(files: dict[str, bytes], executable: set[str] | frozenset = frozenset()) -> bytes:
    """USTAR archive with fixed metadata; mode 0755 for executable inputs, 0644 otherwise."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, body in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            info.mode = 0o755 if name in executable else 0o644
            info.mtime = 0
            archive.addfile(info, io.BytesIO(body))
    return buffer.getvalue()


def build(folder: Path) -> tuple[bytes, dict]:
    """Return ``(zip_bytes, manifest)`` for the project folder."""
    folder = Path(folder)
    spec = json.loads((folder / "project.json").read_text())
    if not isinstance(spec, dict):
        raise ValueError("project.json must be a JSON object")
    check_spec(spec)
    executable: set[str] = set()
    files = collect_inputs(folder, executable)
    if "REPRODUCING.md" in files:
        raise ValueError("REPRODUCING.md is generated from project.json")
    files["REPRODUCING.md"] = reproducing_text(spec)
    roles = spec.get("roles", {})
    unknown = set(roles) - set(files)
    if unknown:
        raise ValueError(f"roles name files that are not packaged: {sorted(unknown)}")
    archive = prepared_tar(files, executable)
    manifest = {
        "task_id": spec["task_id"],
        "title": spec["title"],
        "language": spec.get("language", "Python"),
        "split": "user_project",
        "task_prompt": spec["task_prompt"],
        "questions": spec["questions"],
        "answer_types": spec["answer_types"],
        "prepared_path": "prepared.tar",
        "prepared_sha256": hashlib.sha256(archive).hexdigest(),
        "image": spec.get("image", DEFAULT_IMAGE),
        "input_inventory": [
            {
                "path": name,
                "sha256": hashlib.sha256(body).hexdigest(),
                "bytes": len(body),
                "role": roles.get(name, default_role(name)),
            }
            for name, body in files.items()
        ],
        **{key: spec[key] for key in OPTIONAL_FIELDS if key in spec},
    }
    raw = (json.dumps(manifest, indent=2) + "\n").encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in (("manifest.json", raw), ("prepared.tar", archive)):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, body)
    body = buffer.getvalue()
    # Validate with the same decoder the import endpoint uses.
    from reproscout.project_import import decode_bundle

    decoded, prepared, _ = decode_bundle(body)
    if decoded != manifest or prepared != archive:
        raise ValueError("Bundle does not round-trip through decode_bundle")
    return body, manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="folder with project.json and code/")
    parser.add_argument("--output", type=Path, help="default: <project>/<task_id>.zip")
    parser.add_argument("--check", action="store_true", help="verify an existing ZIP only")
    args = parser.parse_args(argv)
    try:
        body, manifest = build(args.project)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    output = args.output or args.project / f"{manifest['task_id']}.zip"
    if args.check:
        if not output.is_file() or output.read_bytes() != body:
            print(f"{output} differs from a fresh build", file=sys.stderr)
            return 1
    else:
        output.write_bytes(body)
    print(
        json.dumps(
            {
                "bundle": str(output),
                "bundle_sha256": hashlib.sha256(body).hexdigest(),
                "prepared_sha256": manifest["prepared_sha256"],
                "files": len(manifest["input_inventory"]),
                "checked": args.check,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
