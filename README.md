# ReproScout

**An independent MIT 1.125 project by Weibing Wang.** I developed ReproScout to help researchers run original scientific code, inspect evidence behind candidate answers, record attributed reviews, and export portable reports.

ReproScout reruns authors' original scientific code in an offline Docker sandbox, links every answer to the exact output behind it, flags author files that changed, and keeps the evidence when a run fails. An AI agent drives the run but can only execute hash-verified original files, and a reviewer checks the result in a web app or in a portable offline report.

**[Watch the final video (3:47)](https://youtu.be/3fkJ3YcN-SU)** · **[Explore the evidence website](https://wuhubing.github.io/reproscout/)**

The final video covers the problem, the architecture, three key code paths, a completed and a blocked run, and results; its script and sources are in [docs/final-video-script.md](docs/final-video-script.md).
The website is a read-only evidence archive; the authenticated execution app has been verified on the development host.

## Quick start

Requirements:

- Python 3.12 and [`uv`](https://docs.astral.sh/uv/).
- Docker Engine and Docker Compose v2 or later (`docker compose version`), with amd64 support or emulation (on Apple Silicon, for example, Docker through Colima with amd64 emulation).
- A model key: an OpenAI key in `OPENAI_API_KEY` (or `--key-file`), or an OpenAI-compatible provider via `OPENAI_BASE_URL`. If the provider does not implement token counting, also set `REPROSCOUT_REQUEST_COUNTING=local_conservative_estimate`; see [docs/parley-provider.md](docs/parley-provider.md).

```bash
git clone https://github.com/Wuhubing/reproscout.git
cd reproscout
uv sync --locked

# The pinned scikit-learn 1.0.2 runtime image shared by the bundled import examples.
# Importing a ZIP never pulls an image; pull it once before the first run.
docker pull --platform linux/amd64 \
  registry.codeocean.com/published/9765eb0c-6e64-461f-9572-d83aa926b865@sha256:d9941a888badf522e9e605c0afdab854eddbcfe74e8f76b150682541a135f2c4

export OPENAI_API_KEY=...        # never committed, never passed into the sandbox
uv run reproscout serve          # prints: ReproScout workspace: http://127.0.0.1:8765
```

Then, in the browser at <http://127.0.0.1:8765>:

1. **Projects → Import project** opens *Import a reproduction project*. Choose `deliverables/sklearn-diabetes-ols-102.zip` and click **Verify & import**.
2. On the new project card click **New run**, then **Start reproduction**.
3. Open the run. On **Results & review**, click a citation to open the exact output lines behind each answer.
4. Open **Source integrity** to see whether every original input is unchanged.
5. Click **Export report** to download the portable report ZIP; its `report.html` opens offline.

### Bring your own project

`scripts/make_project_bundle.py` turns a folder (`project.json` + `code/` + optional `data/`) into an import ZIP and checks it with the import endpoint's own `decode_bundle`. The worked example is [`deliverables/new-project-demo/`](deliverables/new-project-demo/) (scikit-learn's unchanged digits classification example); import its `sklearn-digits-svc-102.zip` the same way. See [docs/bring-your-own-project.md](docs/bring-your-own-project.md).

```bash
uv run python scripts/make_project_bundle.py deliverables/new-project-demo --check
```

To see how a failure is kept, import `deliverables/diabetes-external-validation-blocked.zip`, a synthetic acceptance fixture whose script needs a data file that is not in the release: the run ends **Blocked**, keeps the partial output and the exact error line, and suggests the next step.

## How it works

```mermaid
flowchart LR
  P["Prepared project<br/>code, data, questions,<br/>SHA-256 inventory, pinned image"] --> S
  subgraph S["Offline Docker sandbox"]
    C["Author code only<br/>no network"]
  end
  A["Agent / model (outside the sandbox)<br/>provider API, per-call budget"] <--> T["Controlled tools<br/>list_files, execute_author,<br/>submit_report"]
  T <--> S
  S --> E["Controller-owned evidence snapshots<br/>+ SHA-256 audit of author files"]
  E --> R["Automated checks<br/>+ attributed review"]
  R --> W["Web app<br/>+ portable offline report"]
```

- **Only original author files run.** `author_command()` in [`src/reproscout/controlled.py`](src/reproscout/controlled.py) refuses any path that is not an inventoried file under `/code` ("Only inventoried original author files can execute"); the model cannot supply code, formulas or interpreter arguments.
- **Hashes are checked before every execution.** `verify()` in the same file re-hashes every inventoried input before each `execute_author` call and refuses execution if any input changed or is missing.
- **Answers must cite successful original execution.** `validate_provenance()` in `controlled.py` rejects any non-null answer whose evidence is not output from a run that exited 0; `submit_report()` in [`src/reproscout/agent.py`](src/reproscout/agent.py) records that submission as `refused` and returns the error to the agent.
- **A source audit runs at shutdown.** `source_audit()` in [`src/reproscout/validation.py`](src/reproscout/validation.py) hashes every inventoried input again before sandbox cleanup and writes `source-audit.json` with the files that changed or went missing.
- **Evidence lives outside the sandbox.** The controller saves command output and captured text/image evidence before returning them to the model, so the agent cannot edit those snapshots. Each generation through `bounded_generate()` reserves a conservative cost before dispatch (see [Budget and pricing](#budget-and-pricing)). In native-counting mode, Inspect may also send an uncapped reasoning-summary probe outside the ledger; the opt-in local-estimate mode suppresses that probe (see [provider limitations](docs/parley-provider.md#inspects-reasoning-summary-probe)).

More detail: [docs/architecture.md](docs/architecture.md).

## Results

- **368 runs across 20 CORE-Bench capsules**, each with a portable evidence report, with 4,448 evidence files whose hashes were re-verified ([`reports/run-index.json`](reports/run-index.json); [`audits/aris/EXPERIMENT_AUDIT.md`](audits/aris/EXPERIMENT_AUDIT.md)).
- **Intended-host acceptance:** all 41 checks passed once on a Mac mini inside MIT's network, while the run on the documented GitHub-hosted Linux target stopped at the first model call because the provider was unreachable ([docs/intended-host-acceptance.md](docs/intended-host-acceptance.md)).
- **Participant study:** in a small formative study, the first-time participant caught both trap cases that the automatic scorer had marked correct, and a repeat participant did the same ([docs/independent-review-study.md](docs/independent-review-study.md)).
- **Lesson experiments:** the earlier lesson A/B experiments did not establish a lesson benefit; they are kept as historical research ([Project history](#project-history)).

**Demonstrated contribution and scope.** ReproScout provides an evidence-linked review workflow for prepared scientific projects. Recorded acceptance runs demonstrate links from candidate answers to original execution output, input and source-integrity checks, attributed reviews, and portable offline reports. Blocked attempts retain execution history and diagnostic evidence. In a [small formative study](docs/independent-review-study.md), one first-time reviewer using the guided web mode identified both the modified-author-code case and the coefficient-vs-median citation; a repeat participant (who had earlier taken a static-pack pilot) did the same. Blocked-run next steps and figure reasoning remained weak points. End-to-end acceptance on the documented deployment target did not complete (the model provider was unreachable from the runner); the full pass ran on a non-target host inside the MIT network ([acceptance record](docs/intended-host-acceptance.md)).

## Limitations

- ReproScout needs a prepared project (author code, data, questions and a pinned image); it does not start from a paper.
- The participant study is small (two people) and was scored by the author, with no blind second scorer.
- The run on the documented deployment target did not complete with the MIT-only provider; the full pass ran on a non-target host.
- There is no public hosted execution service; the website is a read-only evidence archive.
- Verified execution is not semantic correctness: a valid citation does not establish semantic support.
- Hash checks run at execution time (before each `execute_author` call) and at shutdown, not continuously.

## Advanced: reproduce the CORE-Bench experiments

It uses **Inspect AI as infrastructure**, not an existing benchmark task. It does
not fork or invoke `inspect_evals/core_bench` or the original CORE-Agent harness.
See [implementation references](docs/research-references.md).

### What works

- Independent loading and preparation of official CORE-Bench train/test capsules.
- Archived author images pinned by digest; audits of original author inputs.
- No runtime network, privileged mode, host directory mounts, or Docker socket.
- Inspect ReAct with project-owned shell, file, image/PDF, and evidence submission tools.
- External answer scoring, per-call usage accounting, and request cost reservations.
- Original logs, controller-owned evidence snapshots, source-integrity checks,
  a SQLite event index, and portable HTML reports.
- Experiment freeze verification and resumable A/B repetition orchestration.

**Important scope:** the controller pre-provisions the author environment. This is
not an unchanged CORE-Bench Medium result. Image downloads occur before the sample
clock and are recorded separately. A successful pilot is not a benchmark-wide score.

### Install

Requirements: Python 3.12, `uv`, Docker Engine, and Docker Compose v2. The pilot uses
an amd64 author image; Apple Silicon needs Docker's amd64 emulation. Bulk preparation
also needs GnuPG. Allow substantial disk space for archived images.

```bash
git clone https://github.com/Wuhubing/reproscout.git
cd reproscout
uv sync --locked --extra dev
uv run reproscout doctor
uv run reproscout prepare
```

The preparation command downloads only the official training metadata and the
small CULP capsule, verifies checksums, excludes supplied results, and keeps
reference answers in ignored `private/`. Pull the pinned author image:

```bash
docker pull --platform linux/amd64 \
  registry.codeocean.com/published/0609cc4f-8b95-4d94-8fd0-9456d262b3a5@sha256:8627797e74cc92c24dff1abec45d299f62b842f41630be4d0a87421df24c3a5e
```

### Validate and run

```bash
uv run reproscout validate
uv run reproscout run --key-file /absolute/path/to/your-key-file
```

Alternatively, set `OPENAI_API_KEY` in the host process. The key is read in memory,
never copied into the repository or passed to the task container. Do not commit it.
The key file may contain a raw key or a single key assignment. No key is bundled.

`validate` uses a deterministic solver, not an LLM. It checks the runtime, network,
credential/socket absence, empty results, command termination, and original author
execution. `run` starts a fresh container and calls the configured model.

Every run writes a distinct directory under `runs/`. Open its `report.html`, or use
Inspect's general log viewer:

```bash
uv run inspect view --log-dir runs
```

### Understand a run

| File | Meaning |
|---|---|
| `manifest.json` | Exact task, source revision, input hashes, and image digest |
| `config.json` | Model, budget, condition, and repetition |
| `summary.json` | Sample status, scoring, elapsed time, and model costs |
| `submission.json` | Actual agent answers and evidence references |
| `artifacts/` | Controller-recorded tool outputs and image snapshots |
| `artifact-index.json` | Artifact hashes and provenance |
| `source-audit.json` | Whether original source/data changed |
| `diagnosis.json` | Provisional failure category with evidence |
| `budget.json` | Request reservations and actual returned usage |
| `network-events.jsonl` | Each request attempt, failure class, backoff and recovery |
| `retry-context.json` | Earlier infrastructure attempts and remaining shared budgets |
| `logs/*.eval` | Inspect's original trajectory |
| `index.sqlite` | Rebuildable index of trajectory events |

Answer correctness, source integrity, evidence availability, and semantic support
are separate checks. The automatic evidence validator does not establish semantic
support on its own. Missing or failed runs are retained, not silently removed.

### Budget and pricing

The current configuration uses `gpt-5.4-mini-2026-03-17`, low reasoning, one model
request at a time, at most 20 calls and 30 minutes per sample. Each command has a
180-second timeout. Requests reserve a conservative cost before dispatch; retries
use a bounded audited policy: counting retries transient errors, while generation retries require a classified DNS failure without an HTTP response. Unknown failed-call costs retain their reservation. See the frozen network protocol.

Standard API prices checked on November 17, 2026: $0.75/M uncached input tokens,
$0.075/M cached input tokens, and $4.50/M output tokens. See the
[official model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini).
The controller counts complete native requests, with a 60,000-token input cap
and a 2,048-token margin. The policy and historical byte proxy are described in
[validation limits](docs/validation-and-limitations.md); this is separate from the
provider model context window.

Amounts are usage-based estimates, not billing receipts. Inspect reports uncached
input and cache-read tokens separately; both are included correctly in our ledger.

### Tests

```bash
uv run pytest -q
uv run ruff check src tests scripts
uv run ruff format --check src tests scripts
```

At this checkout, `uv run pytest -q` reports 210 passed and 1 skipped; deterministic environment checks run separately through `reproscout validate`.
Tests cover unsafe archives, stale result exclusion, evidence boundaries, original
numeric scoring, cached-token accounting, pre-dispatch reservations, and freeze
integrity. Container checks are run separately through `validate`.

## Project history

Separately, earlier lesson experiments asked whether frozen lessons help subsequent attempts. They did not establish a lesson benefit and are kept as historical research below; they should not be read as isolating a lesson effect.

### GitHub Actions investigation

**GitHub Actions investigation:** [Feasibility, official limits, and a successful real Docker acceptance run](docs/github-actions-feasibility.md). Suitable for repository CI; not wired as the public application compute backend.

### Historical research — v0.6.0: controlled execution and separate fidelity assessment

*This section reports the earlier lesson A/B experiments. It is separate from the product contribution above and does not isolate a lesson effect (see [Research and limitations](#research-and-limitations)).*

All **60 scientific A/B cells** completed under one unchanged freeze: **A 24/30,
B 20/30**. The previous v5 run scored A 20/30 and B 26/30; v4 scored A 25/30
and B 21/30. These are repeated samples on fifteen exposed tasks, not a new
held-out generalization result or proof of a causal lesson effect.

V6 changes B capabilities: it can execute only hash-verified original author files,
read generated outputs and submit typed evidence. It cannot supply replacement
scientific code, formulas, loaders or interpreter arguments. Numeric strings,
booleans and nonfinite numbers are rejected. Non-null citations must trace to a
successful original execution. A retains the exact v5 prompt and four tool schemas;
model, scorer, resource limits, transport and sandbox are unchanged.

**Scoring and fidelity are distinct.** B has 29/30 typed
submissions, 0 accepted type violations,
1 missing submissions and 8 runs
with null answers. B execution statuses: `{'verified_original_execution': 22, 'unverified': 7, 'violated': 1}`.
The solved-and-verified-execution intersection is 20/30.
This verifies a capability boundary and output provenance, not full scientific
coverage or semantic interpretation. A is not automatically certified because it
lacks the controlled ledger; unverified does not mean zero faithful reproductions.
Read the separate semantic review rather than equating score or hashes with fidelity.

Development completed ten scientific cells plus one retained setup failure: A 4/5,
B 3/5. A's extra notebook success replaced a loader in memory; B preserved the
missing-input blocker. All B typed submissions and provenance checks passed, with
three verified original-execution successes. The predeclared gate was not lowered.
48 software tests and two final offline wrapper probes passed; the initial failed
plotting fixture is also retained. See [development evidence](docs/fidelity-development-v6.md).

The [A-decline analysis](docs/baseline-decline-v5.md) accounts for every v4-to-v5
transition: six regressions and one gain. Wrong output selection, a contradiction
of computed medians, reimplemented calculations and failure to submit explain the
observed trajectories. A did not receive B's lessons; causation is not established.

All 60 formal attempts, 0 infrastructure failures,
old results and failed development evidence remain available in 368 portable
reports. Estimated formal model cost: $1.64149; calendar
interval: 138.03 minutes. 506 frozen file hashes
remained unchanged. Costs exclude development, host and image costs.

[Download v0.6.0](https://github.com/Wuhubing/reproscout/releases/tag/v0.6.0) ·
[Results app](reports/index.html) · [Full comparison](docs/controller-comparison.md) ·
[Fidelity interpretation](docs/lessons-analysis.md) · [Focused B follow-up](docs/controlled-followup-v6.md) · [All outcomes](docs/results.md) ·
[Historical v0.6 video](deliverables/reproscout-demo.mp4) · [Delivery guide](docs/delivery-guide.md)

### v0.7 product workflow

**v0.7 product workflow:** [User guide](docs/product-guide.md) · [Offline review dashboard](reports/index.html) · [Release validation](docs/product-release-v7.md). Historical experiments remain available from the dashboard.

### v0.8 local App

**v0.8 local App:** run `uv run reproscout serve` and open `http://127.0.0.1:8765`. [Workspace guide](docs/workspace-guide-v8.md) · [Validation](docs/workspace-release-v8.md) · [Frontend references](docs/frontend-references-v8.md).

### v0.9 public evidence website and new project

**Public evidence website:** [Open ReproScout](https://wuhubing.github.io/reproscout/). Explore published runs, inspect evidence, and download reports. GitHub Pages is read-only; import, execution, and review editing run locally. [New project walkthrough](docs/new-project-walkthrough-v9.md) · [Website deployment](docs/github-pages.md).

### v0.10 authenticated execution pilot

**v0.10 authenticated execution pilot:** browser login, private ZIP uploads, real Docker runs, saved reviews, and report export. [Setup, validation, and deployment status](docs/online-pilot-v10.md). Public execution hosting is pending a server; the existing Pages site remains read-only.

### v11 intended-host acceptance

**Intended-host acceptance (v11): the run on the documented target did not complete; the full pass ran once on a non-target host.** A workflow for a clean amd64 Linux VM installs from the README, serves the app, and drives a completed and a deliberately blocked reproduction through its HTTP API, with automated reviews, restart persistence and offline report checks. On a GitHub-hosted Ubuntu runner (the documented target) it stopped at the first model call because the provider call failed on that runner (it succeeded on the MIT-network host); all 41 gates passed once on a Mac mini inside the MIT network, which is not the documented target. [Results, design and how to run it](docs/intended-host-acceptance.md).

### Review-study mode

**Review-study mode:** build the private study workspace with `scripts/build_review_study_workspace.py`, then run `uv run reproscout serve --study private/review-study/workspace`; see the [facilitator protocol template](deliverables/review-study/protocol-template.md) and the [study results](docs/independent-review-study.md).

### Midpoint video and first delivery

[Midpoint demonstration (4:26)](https://youtu.be/FWAhCytPl-0) · [First-delivery guide](docs/first-delivery.md)

The midpoint video shows prepared-project import, bounded execution, evidence inspection, source integrity, assistant-attributed reviews, and offline report export.

### Research and limitations

**Historical lesson experiments are separate from the product contribution.** The
original plan was a frozen lessons file derived only from development runs, with A and
B sharing model, tools, budget, and task inputs. Later versions departed from that plan:
v5 lessons were revised after exposure to test-pair failures, and v6 also changed B's
execution tools and submission validation. Lessons stayed frozen within each
comparison, but the same fifteen tasks were reused across versions.

Our six frozen pilot experiments did not establish that failure-derived lessons improve
reproduction success. Results were mixed: v5's lessons condition scored higher on
previously exposed tasks, while v6 scored lower and also changed the available tools.
These comparisons do not isolate a lesson effect and do not establish a general or
held-out causal benefit. A future test would need fresh tasks with tools and budgets
held fixed.

Failure labels are provisional operational diagnoses, not an independently
validated attribution study. The application is a local research tool, not a
multi-user service or a general promise to reproduce arbitrary papers.

- [Implementation plan](docs/implementation-plan.md)
- [Research references](docs/research-references.md)
- [AI assistance disclosure](docs/ai-disclosure.md)

Scientific capsules retain their own code/data licenses. Project code is MIT licensed.

[What A and B mean, and why B scores lower](docs/ab-interpretation-v6.md)
