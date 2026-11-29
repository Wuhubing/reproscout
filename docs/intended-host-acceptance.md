# Intended-host end-to-end acceptance (v11)

This acceptance installs ReproScout on a clean machine of the documented deployment type and uses the app the way a reviewer would. It also runs one reproduction that is expected to be blocked and checks that the blocked run leaves useful partial evidence.

The documented deployment target ([online pilot, dedicated Linux deployment](online-pilot-v10.md)) is an amd64 Linux VM with Docker Engine, Docker Compose v2 and Python 3.12. A GitHub-hosted `ubuntu-24.04` runner is a fresh VM of that type. The development Mac has neither Docker nor Node, so the end-to-end path is verified on that runner.

## What the run does

`.github/workflows/intended-host-acceptance.yml` checks out the commit and installs `uv` and Node 22 (pinned actions, no caches). It then runs `python3 scripts/intended_host_acceptance.py --frontend-check`. That driver uses only the standard library and does the following:

1. Records host versions: OS, kernel, runner image, Docker client/server, Compose, uv, Python, Node, npm and git.
2. Installs exactly as the README says: `uv sync --locked --extra dev`, then `uv run reproscout doctor`. It also runs `uv run pytest -q` and records the test counts.
3. Runs `npm ci` and rebuilds the frontend into a scratch directory, then compares it with the committed `src/reproscout/static` bundle. This step is informational only: the server serves the committed bundle, so no Node build is needed to use the app.
4. Pulls the one pinned author image shared by both examples, as the README instructs (`docker pull --platform linux/amd64 …`). The app never pulls images silently.
5. Starts the real app with `uv run reproscout serve` on a loopback port. From then on it works only through the HTTP API, with the same Host, Origin and CSRF headers the browser sends:
   - `POST /api/projects/import`: uploads each example ZIP.
   - `POST /api/runs`: launches each run with a cap of 10 model calls, 300 seconds and $0.10. It then polls `GET /api/runs` until the job finishes.
   - `GET /api/runs/<id>` and `GET /api/runs/<id>/evidence`: read the assessment and the retained outputs.
   - `POST /api/runs/<id>/review`: saves a review for every question.
   - `GET /api/runs/<id>/export`: downloads the portable report ZIP.
6. Stops the server and starts it again. It checks that both projects, both runs, their outcomes, the reviewed-question counts and the review attribution are still there. It also checks that a fresh export has the same contents.
7. Unzips each export and checks it offline. Every local `href`/`src` in every HTML file must resolve inside the export, and every `#L<n>` anchor must exist. Every cited evidence line (candidate, review and blocker citations) must open a line view of a retained output, and every partial artifact must be linked from `report.html`.
8. Writes `intended-host-acceptance-v11.json` to `actions-evidence/` and to `reports/`. Status and gates are computed from measured values only. Command logs, server and worker logs, both export ZIPs and their unzipped contents are kept in `actions-evidence/` for the artifact upload.

## The two examples

| Example | ZIP | Expected outcome |
| --- | --- | --- |
| Completed | `deliverables/sklearn-diabetes-ols-102.zip`: unchanged upstream scikit-learn example | `completed`, three cited numeric answers |
| Blocked | `deliverables/diabetes-external-validation-blocked.zip`: small fixture written for this acceptance | `blocked`, null answers, blocker record |

The blocked fixture is built by `scripts/build_blocked_example.py`. Its output is deterministic: there are no timestamps, and `--check` verifies the committed ZIP and manifest byte for byte. The manifest is in `manifests/import-examples/diabetes-external-validation-blocked.json`. It uses the same pinned image as the diabetes example, so no second image is pulled. Its script, `code/external_validation.py`, does the following:

- fits the internal model on the diabetes data packaged with scikit-learn;
- prints the internal coefficient and test MSE, and writes `/results/internal_fit.txt` (partial output);
- looks for `/data/external_cohort.csv`, which its README documents as required but which is not included in the release;
- falls back to downloading that file, which fails in the offline sandbox with `urllib.error.URLError: … Temporary failure in name resolution`.

This models a common release defect: a required input is missing and the code fetches data at runtime. The download URL is on the reserved `example.org` domain, so it never pretends to be a real archive. The fixture is not upstream science and makes no scientific claim.

The existing controller then records the following. No product logic was added for this case.

- **Execution history**: `execution-ledger.json` shows the original script started and then failed.
- **stdout/stderr**: stdout keeps the internal results printed before the failure. stderr keeps the traceback. Both are partial artifacts from a failed execution and are not treated as verified results.
- **Input audit**: `source-audit.json` confirms the inventoried inputs were unchanged.
- **Blocker and next action**: `blocker.json` records `offline_dependency`, cites the stderr line, and gives the next action ("Provide the exact author-required data or dependency in a newly prepared input; retain this attempt"). It also stops further execution.

The driver fails if any of these records is missing. It also fails if the outcome is not exactly `blocked`.

## Reviews are automated, not human

The driver saves reviews with `reviewer_kind: "automated"` and reviewer `reproscout-intended-host-acceptance (scripted check)`. `review.py` now accepts `automated` alongside `assistant` and `human`. The review logic is deliberately mechanical:

- A candidate is marked `supported` only when its cited lines literally contain the value. The rationale states that metric, object and unit agreement were not judged by a human.
- A missing value is marked `uncertain` and cites the blocker's stderr line.

These reviews show that the review workflow, its storage and its export work. They are not independent validation of scientific correctness.

## What this does and does not show

It shows the following, for one recorded attempt:

- A clean VM of the documented deployment type can install the locked dependencies and pass `doctor` and the test suite.
- It can serve the app and run both a completed and a blocked reproduction through the app's own API.
- It can save attributed reviews, export portable reports with working offline links and citations, and keep everything across a server restart.

It does not show:

- that the public hosted service works. This is a CI VM on loopback, not the HTTPS/Caddy/login deployment in `online-pilot-v10.md`, and no public execution host exists yet;
- reliability, throughput or multi-user behaviour;
- independent human review;
- that GitHub Actions is a suitable production compute backend. See [GitHub Actions feasibility](github-actions-feasibility.md): the safety posture is unchanged (fixed examples only, owner-only manual dispatch, first attempt only, pinned actions, no persisted credentials, no dependency cache, $0.10 per-run model cap, one-day artifact retention).

## Running it

The workflow only appears for `workflow_dispatch` after the file exists on the **default branch** (`main`). After it has been merged there, a dispatch may target any branch:

```bash
gh workflow run intended-host-acceptance.yml --ref <branch>
gh run list --workflow intended-host-acceptance.yml --limit 1
gh run watch <run-id>
gh run download <run-id> --dir reports/intended-host-acceptance/<run-id>
cp reports/intended-host-acceptance/<run-id>/intended-host-acceptance-<run-id>-1/intended-host-acceptance-v11.json reports/
```

The repository secret `REPROSCOUT_CI_OPENAI_API_KEY` must exist for the run. It is passed only to the driver step and is kept only in the server's environment. The install, doctor, test and npm subprocesses do not receive it. Remove the secret again after the run if it is meant to be temporary. Artifacts expire after one day, so download them promptly. Commit the JSON report and the evidence worth keeping.

On a host without Docker or a credential, run the API path locally:

```bash
python3 scripts/intended_host_acceptance.py --dry-run --evidence /tmp/acceptance-dry-run
```

The dry run installs, runs `doctor` and the tests, and starts the real server in a temporary workspace. It imports both ZIPs through the API. It then reviews, exports, restarts and link-checks two retained historical runs that stand in for the executions. It makes no Docker or model calls and never writes `reports/intended-host-acceptance-v11.json`.
