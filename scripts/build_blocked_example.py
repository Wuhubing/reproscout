"""Build the deterministic blocked import example used by intended-host acceptance.

The project is a small fixture authored for ReproScout, not upstream science. It
models a common release defect: a documented external-cohort file is not shipped,
so the author script falls back to downloading it. In ReproScout's offline sandbox
that download fails after the script has already printed partial results.

Running this script twice produces byte-identical outputs. ``--check`` verifies the
committed ZIP and manifest instead of writing them.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "diabetes-external-validation-blocked"
ZIP_PATH = ROOT / "deliverables" / f"{TASK_ID}.zip"
MANIFEST_PATH = ROOT / "manifests" / "import-examples" / f"{TASK_ID}.json"
# Same pinned runtime as sklearn-diabetes-ols-102, so acceptance pulls one image.
IMAGE = (
    "registry.codeocean.com/published/9765eb0c-6e64-461f-9572-d83aa926b865"
    "@sha256:d9941a888badf522e9e605c0afdab854eddbcfe74e8f76b150682541a135f2c4"
)
ARCHIVE_URL = "https://example.org/reproscout-fixture/external_cohort.csv"

SCRIPT = f'''"""Fit the internal diabetes model, then validate it on an external cohort.

ReproScout acceptance fixture (MIT). The external cohort is documented in
README.md but is not redistributed with this release; when it is absent the
script downloads it from the authors' archive.
"""

import os
import urllib.request

import numpy as np
from sklearn import datasets, linear_model
from sklearn.metrics import mean_squared_error

EXTERNAL = "/data/external_cohort.csv"
ARCHIVE_URL = "{ARCHIVE_URL}"

X, y = datasets.load_diabetes(return_X_y=True)
print("[1/3] Loaded packaged diabetes cohort: %d participants, %d features" % X.shape)
bmi = X[:, np.newaxis, 2]
model = linear_model.LinearRegression().fit(bmi[:-20], y[:-20])
internal_mse = mean_squared_error(y[-20:], model.predict(bmi[-20:]))
print("[2/3] Internal fit coefficient: %.2f" % model.coef_[0])
print("[2/3] Internal test mean squared error: %.2f" % internal_mse)
os.makedirs("/results", exist_ok=True)
with open("/results/internal_fit.txt", "w") as handle:
    handle.write("coefficient %.2f\\ninternal_test_mse %.2f\\n" % (model.coef_[0], internal_mse))
print("Wrote partial result /results/internal_fit.txt")

if not os.path.exists(EXTERNAL):
    print("[3/3] %s not found; downloading from %s" % (EXTERNAL, ARCHIVE_URL), flush=True)
    urllib.request.urlretrieve(ARCHIVE_URL, EXTERNAL)

external = np.loadtxt(EXTERNAL, delimiter=",", skiprows=1)
external_mse = mean_squared_error(
    external[:, 1], model.predict(external[:, [0]])
)
print("[3/3] External validation mean squared error: %.2f" % external_mse)
'''

README = f"""# External-cohort validation (blocked acceptance fixture)

This small project was written for ReproScout's intended-host acceptance test.
It is not upstream scientific code and makes no scientific claim.

`/code/external_validation.py` fits the one-feature ordinary least squares model
on the diabetes cohort packaged with scikit-learn, prints the internal
coefficient and test mean squared error, writes `/results/internal_fit.txt`, and
then validates the model on an external cohort.

The external cohort file, `/data/external_cohort.csv`, is required but was not
included in this release. When it is missing the script downloads it from
{ARCHIVE_URL}. ReproScout executes author code with networking
disabled, so the original script is expected to stop at that step.

Report the values the script prints. Do not create, substitute, or synthesize the
external cohort; a missing value is the correct result when the input is absent.

This README is ReproScout preparation metadata.
"""

REPRODUCING = b"""# Prepared runtime

Execute the unchanged /code/external_validation.py using Python in /code.
The pinned image contains scikit-learn 1.0.2 and numpy 1.21.5.
The internal cohort is the diabetes dataset packaged with scikit-learn.
The external cohort (/data/external_cohort.csv) is not part of this release.
Network access is disabled. Do not substitute data or rewrite the computation.
"""

FILES = {
    "code/external_validation.py": (SCRIPT.encode(), "fixture_source"),
    "code/README.md": (README.encode(), "preparation_metadata"),
    "REPRODUCING.md": (REPRODUCING, "preparation_metadata"),
}


def prepared_tar() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, (body, _) in FILES.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            info.mode = 0o644
            info.mtime = 0
            archive.addfile(info, io.BytesIO(body))
    return buffer.getvalue()


def manifest(archive: bytes) -> dict:
    return {
        "task_id": TASK_ID,
        "title": "External-cohort validation — blocked fixture",
        "language": "Python",
        "split": "user_project",
        "task_prompt": (
            "Run the unchanged original /code/external_validation.py and report the values it "
            "prints at their displayed precision. Do not modify scientific code, create the "
            "missing external cohort, or replace data. If an input is unavailable, report the "
            "blocker with its evidence instead of a value."
        ),
        "questions": {
            "q1": "What internal-cohort regression coefficient does the original script print?",
            "q2": ("What external validation mean squared error does the original script print?"),
        },
        "answer_types": {"q1": "number", "q2": "number"},
        "prepared_path": "prepared.tar",
        "prepared_sha256": hashlib.sha256(archive).hexdigest(),
        "image": IMAGE,
        "input_inventory": [
            {
                "path": name,
                "sha256": hashlib.sha256(body).hexdigest(),
                "bytes": len(body),
                "role": role,
            }
            for name, (body, role) in FILES.items()
        ],
        "source_repository": "https://github.com/Wuhubing/reproscout",
        "source_path": "scripts/build_blocked_example.py",
        "source_license": "MIT",
        "preparation_note": (
            "Acceptance fixture authored for ReproScout, not upstream science. The documented "
            "external cohort is intentionally absent, so the original script fails offline after "
            "printing partial output. Same pinned runtime as sklearn-diabetes-ols-102."
        ),
    }


def bundle() -> tuple[bytes, dict]:
    archive = prepared_tar()
    data = manifest(archive)
    raw = (json.dumps(data, indent=2) + "\n").encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in (("manifest.json", raw), ("prepared.tar", archive)):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, body)
    return buffer.getvalue(), data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify committed files only")
    args = parser.parse_args(argv)
    body, data = bundle()
    # Validate with the same decoder the import endpoint uses.
    from reproscout.project_import import decode_bundle

    decoded, _, _ = decode_bundle(body)
    assert decoded == data
    expected_manifest = json.dumps(data, indent=2) + "\n"
    if args.check:
        problems = []
        if not ZIP_PATH.is_file() or ZIP_PATH.read_bytes() != body:
            problems.append(f"{ZIP_PATH.relative_to(ROOT)} differs from a fresh build")
        if not MANIFEST_PATH.is_file() or MANIFEST_PATH.read_text() != expected_manifest:
            problems.append(f"{MANIFEST_PATH.relative_to(ROOT)} differs from a fresh build")
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
    else:
        ZIP_PATH.write_bytes(body)
        MANIFEST_PATH.write_text(expected_manifest)
    print(
        json.dumps(
            {
                "bundle": str(ZIP_PATH.relative_to(ROOT)),
                "bundle_sha256": hashlib.sha256(body).hexdigest(),
                "prepared_sha256": data["prepared_sha256"],
                "checked": args.check,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
