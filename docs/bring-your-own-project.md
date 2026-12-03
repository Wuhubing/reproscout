# Bring your own project

`scripts/make_project_bundle.py` turns a small project folder into the portable ZIP that the
workspace's **Projects → Import** dialog accepts (exactly `manifest.json` + `prepared.tar`).

```sh
uv run python scripts/make_project_bundle.py path/to/my-project            # writes <task_id>.zip in the folder
uv run python scripts/make_project_bundle.py path/to/my-project --output my.zip
uv run python scripts/make_project_bundle.py path/to/my-project --check    # verify an existing ZIP is fresh
```

## Folder layout

```
my-project/
  project.json      # metadata and questions (below)
  code/             # author scripts, README, LICENSE — copied byte for byte
  data/             # optional input files
```

Every regular file under `code/` and `data/` is packaged and inventoried with its SHA-256
and size. `data/` may be absent; if `code/` or `data/` is itself a symbolic link (including a
dangling one) or not a directory, packaging fails. `.DS_Store`, `__pycache__`, `.git` and
`.ipynb_checkpoints` are skipped. Symbolic
links, special files, and names with spaces, leading dots/dashes, or other unusual characters
are rejected. `REPRODUCING.md` is generated from `project.json`; do not put one in the folder.

## project.json

| Field | Required | Meaning |
| --- | --- | --- |
| `task_id` | yes | Project ID: letters, digits, `.`, `_`, `-` |
| `title` | yes | Shown in Projects |
| `task_prompt` | yes | What the agent must do, e.g. "Run the unchanged /code/x.py and report…" |
| `reproducing` (or `run_instructions`) | yes | How to run it; becomes `REPRODUCING.md` |
| `questions` | yes | `{"q1": "...", "q2": "..."}`, 1–30 questions |
| `answer_types` | yes | Same keys; each `number`, `string` or `number_list` |
| `language` | no | Default `Python` |
| `image` | no | Digest-pinned image (`name@sha256:` plus 64 hex digits); default is the scikit-learn 1.0.2 image used by the bundled examples |
| `roles` | no | Override inventory roles per path (default: `license` for LICENSE/COPYING, `input_data` under `data/`, `author_source` otherwise) |
| `source_repository`, `source_commit`, `source_path`, `source_license`, `preparation_note` | no | Provenance, copied into the manifest |

The output is deterministic (fixed timestamps, sorted entries, USTAR tar) and is checked with
the import endpoint's own `decode_bundle` before it is written.

## Constraints

- The code must run inside the pinned image (default: Python with scikit-learn 1.0.2,
  numpy 1.21.5, scipy 1.7.3, matplotlib 3.5.1). Importing a ZIP never pulls an image; the
  image must already be present in the local Docker/Colima.
- Execution has no network. Anything the code downloads must be shipped in `data/` or be
  packaged with a library in the image.
- You must write explicit questions about values the code prints or writes. ReproScout does
  not invent questions and is not given reference answers.
- Upload limit 50 MiB; expanded inputs 128 MiB.
- File contents are copied unchanged, but other filesystem metadata is not: each packaged file
  gets mode `0755` if any execute bit is set in the source folder and `0644` otherwise (the same
  rule as ReproScout's CORE-Bench preparation), with fixed owner and timestamps. The controller
  invokes supported entry points through their interpreters (`python file.py`, `bash file.sh`).
  Running a packaged executable directly (for example, `./helper.sh` from `run.sh`) relies on
  that preserved bit and has not been verified in a live Docker run; projects that depend on
  other permissions, ownership or timestamps need a preparation workflow that preserves them.

Worked example: `deliverables/new-project-demo/` (scikit-learn's digits classification
example), built with
`uv run python scripts/make_project_bundle.py deliverables/new-project-demo`.
