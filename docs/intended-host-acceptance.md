# Intended-host end-to-end acceptance (v11)

**Status: implemented; intended-host execution pending.** The workflow, driver, blocked example and checks are in the repository. The Docker-free parts have passed locally (unit tests and `--dry-run`). The workflow has not yet run on a GitHub-hosted runner, so no result from the intended host exists yet. Outcomes and error messages below are what the run is **expected** to produce until a retained runner report replaces them. See [Recorded runner result](#recorded-runner-result).

This acceptance installs ReproScout on a clean machine of the documented deployment type and uses the app the way a reviewer would. It also runs one reproduction that is expected to be blocked and checks that the blocked run leaves useful partial evidence.

The documented deployment target ([online pilot, dedicated Linux deployment](online-pilot-v10.md)) is an amd64 Linux VM with Docker Engine, Docker Compose v2 and Python 3.12. A GitHub-hosted `ubuntu-24.04` runner is a fresh VM of that type. The development Mac has neither Docker nor Node, so the end-to-end path is designed to be verified on that runner.

## What the run does

`.github/workflows/intended-host-acceptance.yml` checks out the commit and installs `uv` and Node 22, using pinned actions and no caches. It then runs `python3 scripts/intended_host_acceptance.py --frontend-check`. That driver uses only the standard library and does the following:

1. Records host versions: OS, kernel, runner image, Docker client/server, Compose, uv, Python, Node, npm and git.
2. Installs exactly as the README says: `uv sync --locked --extra dev`, then `uv run reproscout doctor`. It also runs `uv run pytest -q` and records the test counts.
3. Runs `npm ci` and rebuilds the frontend into a scratch directory, then compares it with the committed `src/reproscout/static` bundle. This step is informational only: the server serves the committed bundle, so no Node build is needed to use the app.
4. Pulls the one pinned author image shared by both examples, as the README instructs (`docker pull --platform linux/amd64 …`). The app never pulls images silently.
5. Runs an informational fixture probe that makes no model calls and does not gate the result. It executes the blocked fixture once in the pinned image with `--network none` and keeps the exact stderr. This separates registry, runtime and DNS behaviour from the paid controller runs. This CI-only probe mounts the fixture code read-only; the product sandbox never uses host mounts.
6. Records the non-secret provider settings (base URL host and request-counting mode). Then, on the host and before the server starts, it prewarms the tiktoken `o200k_base` encoding into `TIKTOKEN_CACHE_DIR`, a per-run directory under the runner's temp directory that is not cached across runs. The server and controller inherit that variable. Prewarm failure fails acceptance. The author sandbox stays offline and never needs the encoding.
7. Starts the real app with `uv run reproscout serve` on a loopback port. From then on it works only through the HTTP API, with the same Host, Origin and CSRF headers the browser sends:
   - `POST /api/projects/import`: uploads each example ZIP.
   - `POST /api/runs`: launches each run with a cap of 10 model calls, 300 seconds and $0.10. It then polls `GET /api/runs` until the job finishes.
   - `GET /api/runs/<id>` and `GET /api/runs/<id>/evidence`: read the assessment and the retained outputs.
   - `POST /api/runs/<id>/review`: saves a review for every question.
   - `GET /api/runs/<id>/export`: downloads the portable report ZIP.
8. Stops the server and starts it again. It checks that both projects, both runs, their outcomes, the reviewed-question counts and the review attribution are still there. It also checks that a fresh export has the same contents.
9. Unzips each export and checks it offline (see [Gates](#gates)).
10. Writes `intended-host-acceptance-v11.json` to `actions-evidence/` and to `reports/`. Status and gates are computed from measured values only. Command logs, server and worker logs, both export ZIPs and their unzipped contents are kept in `actions-evidence/` for the artifact upload.

There are two runs at a $0.10 cap each, so the workflow's combined model reservation is at most $0.20.

## Model provider

CI uses **MIT Parley**, an OpenAI-compatible Responses endpoint. The workflow step sets:

- `OPENAI_API_KEY` from the repository secret `REPROSCOUT_CI_OPENAI_API_KEY`, which now holds a Parley key;
- `OPENAI_BASE_URL=https://parley.api.mit.edu/v1`;
- `REPROSCOUT_REQUEST_COUNTING=local_conservative_estimate`.

Parley does not implement `POST /v1/responses/input_tokens`, so the controller cannot use its default native token counting. It uses the opt-in conservative local estimate instead: an `o200k_base` token count multiplied by a safety factor, plus a margin. Each estimate is compared with the provider's reported usage in the budget ledger. That mode, and its measured margins against real Parley calls, are documented in `docs/parley-provider.md`, which arrives with the separate provider-counting change. That change must be merged together with this acceptance; on its own, this branch ignores the variable.

Costs in the report are **estimates at OpenAI list price** for the configured model (`configs/pilot.json`). Parley's actual billing may differ. The report records `provider.base_url_host`, `provider.request_counting`, the model and this cost basis. It never records the key.

## Gates

Each gate is computed from measured values. A missing value counts as a failure, never as a pass.

- **Install and host**: `uv sync` and `doctor` succeed, Docker and Compose are available, the image pull succeeds, and `pytest` passes.
- **Per run**:
  - the import returns 201 and the job finishes;
  - there was no infrastructure failure;
  - the review save returns 201.
- **Telemetry**: `model_calls`, `cost_estimated_usd` and `cost_uncached_upper_usd` are present, finite and nonnegative. Calls must be greater than zero because these are real controller runs. If any value is missing or invalid, acceptance fails and the report's `totals` stays `null`. Missing usage is never reported as zero.
- **Exported files**: each export contains `report.html`, `manifest.json`, `summary.json`, `review-assessment.json`, `artifact-index.json`, `source-audit.json` and `execution-ledger.json`. The blocked export must also contain `blocker.json`.
- **Input audit**:
  - every exported manifest inventory entry equals the corresponding entry inside the imported ZIP, matched by path, with the same `sha256`, `bytes` and `role`. Duplicate paths or missing or invalid hashes fail;
  - the exported `source-audit.json` reports `unchanged: true`, an empty `changed_or_missing`, and `checked_files` equal to the number of inventoried files.
- **Review coverage**: the saved review covers every manifest question and is attributed as `automated`.
- **Links and citations**:
  - Every local `href`/`src` in every HTML file resolves inside the export, and every `#L<n>` anchor exists.
  - There must be at least one HTML file and at least one local reference.
  - Every cited evidence line (candidate, review and blocker) opens a line view of a retained output, and at least one citation exists.
  - Every partial artifact is linked from `report.html`.
  - For the completed run, every candidate citation must have its own exact `<artifact>.html#L<line_start>` link among the parsed `href` values of `report.html`. A link to another line of the same file, or plain text, does not count.
- **Outcomes**: the completed run must be `completed`, and the blocked run must be exactly `blocked`.
- **Blocked evidence**: the check uses the execution named by `blocker.json`'s `execution_id`.
  - That execution must be a failed original `execute_author` execution in the exported ledger, and its recorded path must be the fixture's `/code/external_validation.py`.
  - The partial stdout and the cited stderr must carry that exact execution ID and must not be marked as verified. Output from any other failed execution does not count.
  - The stdout must be nonempty and contain the fixture's internal-result lines: `Internal fit coefficient:`, `Internal test mean squared error:` and `Wrote partial result`. The gate checks that these lines are present, not their numbers.
  - The stderr must contain a `URLError` line that the offline-blocker detector accepts.
  - Every line cited in `blocker.json` must be one of those signature lines.
  - The blocker must also have a next action.
- **Persistence**: everything listed in step 8 survives the restart.

## The two examples

| Example | ZIP | Expected outcome |
| --- | --- | --- |
| Completed | `deliverables/sklearn-diabetes-ols-102.zip`: unchanged upstream scikit-learn example | `completed`, three cited numeric answers |
| Blocked | `deliverables/diabetes-external-validation-blocked.zip`: small fixture written for this acceptance | `blocked`, null answers, blocker record |

The blocked fixture is built by `scripts/build_blocked_example.py`. Its output is deterministic: there are no timestamps, and `--check` verifies the committed ZIP and manifest byte for byte. The manifest is in `manifests/import-examples/diabetes-external-validation-blocked.json`. It uses the same pinned image as the diabetes example, so no second image is pulled. Its script, `code/external_validation.py`, does the following:

- fits the internal model on the diabetes data packaged with scikit-learn;
- prints the internal coefficient and test MSE, and writes `/results/internal_fit.txt` (partial output);
- looks for `/data/external_cohort.csv`, which its README documents as required but which is not included in the release;
- falls back to downloading that file.

The download is **expected** to fail in the offline sandbox with `urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>`. That wording was observed in an earlier offline capsule run on the development host and in a local simulation. Docker's `network_mode: none` guarantees there is no network, but not Python's exact message. The fixture probe and the runner report will record the actual wording. The detector also accepts `Network is unreachable`.

This models a common release defect: a required input is missing and the code fetches data at runtime. The download URL is on the reserved `example.org` domain, so it never pretends to be a real archive. The fixture is not upstream science and makes no scientific claim.

If the run behaves as expected, the existing controller records the following. No product logic was added for this case.

- **Execution history**: `execution-ledger.json` shows the original script started and then failed.
- **stdout/stderr**: stdout keeps the internal results printed before the failure. stderr keeps the traceback. Both are partial artifacts from a failed execution and are not treated as verified results.
- **Input audit**: `source-audit.json` confirms the inventoried inputs were unchanged.
- **Blocker and next action**: `blocker.json` records `offline_dependency`, cites the stderr line, and gives the next action ("Provide the exact author-required data or dependency in a newly prepared input; retain this attempt"). It also stops further execution.

The gates above fail acceptance if any of these records is missing or does not match.

## Reviews are automated, not human

The driver saves reviews with `reviewer_kind: "automated"` and reviewer `reproscout-intended-host-acceptance (scripted check)`. `review.py` now accepts `automated` alongside `assistant` and `human`. The review logic is deliberately mechanical:

- A candidate is marked `supported` only when its cited lines literally contain the value. The rationale states that metric, object and unit agreement were not judged by a human.
- A missing value is marked `uncertain` and cites the blocker's stderr line.

These reviews exercise the review workflow, its storage and its export. They are not independent validation of scientific correctness.

## What a passing run would and would not show

A passing run would show the following, for one recorded attempt:

- A clean VM of the documented deployment type can install the locked dependencies and pass `doctor` and the test suite.
- It can serve the app and run both a completed and a blocked reproduction through the app's own API.
- It can save attributed reviews, export portable reports with working offline links and citations, and keep everything across a server restart.

It would not show:

- that the public hosted service works. This is a CI VM on loopback, not the HTTPS/Caddy/login deployment in `online-pilot-v10.md`, and no public execution host exists yet;
- reliability, throughput or multi-user behaviour;
- independent human review;
- that GitHub Actions is a suitable production compute backend. See [GitHub Actions feasibility](github-actions-feasibility.md). The safety posture is unchanged: fixed examples only, owner-only manual dispatch, first attempt only, pinned actions, no persisted credentials, no dependency cache, a $0.10 cap per run ($0.20 for the workflow) and one-day artifact retention.

## Credential boundary

The repository secret `REPROSCOUT_CI_OPENAI_API_KEY`, which holds a Parley key, is passed as `OPENAI_API_KEY` to the single driver step. It is therefore present in this host-side process tree:

- the driver;
- the `uv run reproscout serve` server process;
- the controller worker that the server launches for each run, which calls the model provider.

The install (`uv sync`), version probes, `doctor`, `pytest`, the tiktoken prewarm and `npm` subprocesses run with the key removed from their environment. Only the key is removed. `OPENAI_BASE_URL`, `REPROSCOUT_REQUEST_COUNTING` and `TIKTOKEN_CACHE_DIR` are not secret and are passed through. The author container never receives it: the sandbox's environment contains only thread-count and encoding settings, it has no network, and the key never appears in its Compose file. Portable exports exclude raw `.eval` logs, and the trace export refuses text that looks like a key.

Server and worker logs are uploaded as artifacts. No key disclosure has been observed, but those logs have not yet been inspected after a live provider error.

## Running it

The workflow only appears for `workflow_dispatch` after the file exists on the **default branch** (`main`). After it has been merged there, a dispatch may target any branch:

```bash
gh workflow run intended-host-acceptance.yml --ref <branch>
gh run list --workflow intended-host-acceptance.yml --limit 1
gh run watch <run-id>
gh run download <run-id> --dir reports/intended-host-acceptance/<run-id>
cp reports/intended-host-acceptance/<run-id>/intended-host-acceptance-<run-id>-1/intended-host-acceptance-v11.json reports/
```

The secret must exist for the run. Remove it again afterwards if it is meant to be temporary. Artifacts expire after one day, so download them promptly. Commit the JSON report and the evidence worth keeping.

On a host without Docker or a credential, run the API path locally:

```bash
python3 scripts/intended_host_acceptance.py --dry-run --evidence /tmp/acceptance-dry-run
```

The dry run installs, runs `doctor` and the tests, and starts the real server in a temporary workspace. It imports both ZIPs through the API. It then reviews, exports, restarts and link-checks two retained historical runs that stand in for the executions. It makes no Docker or model calls, reports `totals: null`, and never writes `reports/intended-host-acceptance-v11.json`. It does not exercise the blocked fixture's Docker execution or the execution and blocked-evidence gates.

## Recorded runner result

_Pending. Fill in after the first runner execution. Report the result as observed, including a failure._

| Field | Value |
| --- | --- |
| GitHub run id | _pending_ |
| Commit | _pending_ |
| Runner image (ImageOS / ImageVersion) | _pending_ |
| Overall status and failed gates | _pending_ |
| Completed run: outcome, model calls, estimated cost | _pending_ |
| Blocked run: outcome, observed stderr signature, blocker next action | _pending_ |
| Fixture probe: exit code and stderr signature | _pending_ |
| Provider host / counting mode / tiktoken prewarm | _pending_ |
| Restart persistence | _pending_ |
| Evidence location | _pending_ (`reports/intended-host-acceptance-v11.json` and retained artifact contents) |
