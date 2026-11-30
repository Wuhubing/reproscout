# Result-to-Claim Gate

**Date**: 2026-11-29
**Skill**: ARIS `/result-to-claim` (layer 2 of the audit chain)
**Judge**: Codex MCP, requested model `gpt-6-astra`, reasoning `ultra`, read-only. Thread `01a22992-f30a-7e22-87c2-8b61c23b8a51`.
**Executor**: Claude Opus 5.5. It collected evidence and routed the claims. It did not judge them.
**Integrity status**: **warn** (see `EXPERIMENT_AUDIT.md`). The tag `[INTEGRITY: WARN]` applies to every verdict below.

## Deterministic evidence pre-check

The claim list is in `.aris/claims.json` and the results are in `.aris/evidence_precheck.json`.

| Claim | Status |
|---|---|
| v6 cost 1.6414878 | verified |
| v6 verified original execution = 22 | verified |
| v6 solved ∩ verified = 20 | verified |
| semantic review supported = 27 | verified (counts question-level annotations, not reproductions) |
| v6 calendar 138.03 min | derived: `calendar_interval_seconds/60` in `reports/controller-comparison.json`; matches |
| 506 frozen hashes | derived: count of hash entries in `experiments/prepared-v6/freeze.json`; matches |
| 368 reports | derived: `len(reports/run-index.json)`; matches |

No claim has hallucinated evidence.

## Verdicts

| Claim | claim_supported | confidence |
|---|---|---|
| **R1**: lessons distilled from failures improve later attempts | **no** | high |
| **R2**: v6 restricted execution and output provenance | **yes**, within the tested interface | high |
| **P1**: evidence inspection, attributed review, offline report | **yes**, as a bounded engineering contribution | high |

### R1: lesson hypothesis is not supported
- **Supported:** the outcomes are mixed. v5 favours B (26 vs 20). v2, v4, and v6 favour A. v1 is a tie. The v3 result is dominated by token-counting failures. The defensible statement is that these experiments **did not establish a consistent lesson benefit**.
- **Not supported:** any general or held-out causal benefit.
  - The v5 lessons respond to failures on the exposed test set, and the v5 gate was amended.
  - v6 changes tools and validation as well as lessons.
  - The six versions are not six independent replications.
  - These results also do **not** prove that lessons never help.
- **Missing:**
  - a fresh, unexposed cohort;
  - lesson text as the *only* intervention, with tools and budgets identical in both arms;
  - a development gate and analysis plan fixed before the runs;
  - uncertainty estimates that account for repeated capsules;
  - digest-checked references and conformance with the official scorer.
- **Suggested wording:**
  > "Our six frozen pilot experiments did not establish that failure-derived lessons improve reproduction success. Results were mixed: v5's lessons condition scored higher on previously exposed tasks, while v6 scored lower and also changed the available tools. These results do not establish a general or held-out causal benefit from lessons."
- **Next experiment (optional):** 10–15 fresh capsules × 2 arms × 2 repetitions, with everything frozen before evaluation. If this cannot be done within the deadline, **keep the non-finding. Do not rerun the exposed cohort.**

### R2: capability boundary is supported, narrowly
- **Supported:**
  - 29/30 typed submissions;
  - 0 accepted type violations;
  - 22 verified, 7 unverified, 1 violated;
  - 20 runs both verified and solved;
  - 4 non-null submissions were *refused* for lacking provenance, which is affirmative evidence that enforcement works.
- **Not supported:**
  - semantic correctness, complete reproduction, or resistance to bypass in general;
  - integrity of the inputs throughout execution (inputs are checked before dispatch and audited after);
  - the 27 semantic "supported" judgments are question-level annotations made with assistant help, and the median/mean criterion is inconsistent;
  - A's "unverified" status means A had no instrumentation, not that A had zero faithful runs.
- **Suggested wording:**
  > "In v6, condition B restricted agent execution to hash-checked original author entry points through controller wrappers and required typed submissions with successful-execution provenance for non-null answers. Of 30 attempts, 22 met execution-and-provenance checks and 20 also passed answer scoring; seven remained unverified and one was flagged for changed inputs. These controls establish execution restrictions and output lineage, while semantic correctness requires separate review."
- **Next (about 1 day):**
  - 12–15 deterministic negative integration cases: modified or unlisted files, injected arguments, path aliases, invalid types, failed, stale, or cross-run citations, and input mutation;
  - re-review the 31 non-null B answers with a fixed rubric and resolve the two median cases.

### P1: product contribution is supported; researcher benefit is not evaluated
- **Supported:**
  - links from answers to outputs;
  - inspection of input and source integrity;
  - attributed reviews with history;
  - an offline report;
  - v10: three saved *assistant* reviews, export, logout revocation, and restart persistence;
  - the blocked workspace run keeps its history, stderr, unchanged-input checks, and a proposed next action (`reports/workspace-runs/20261119T025816155426Z-capsule-0940461-run-A1/review-assessment.json:39`).
- **Not supported:**
  - usability for independent researchers, or faster or more accurate review;
  - general reproduction of arbitrary projects;
  - a portable *execution* environment (the report is portable; the environment is not);
  - deployment on the intended host;
  - the blocked example does not show partial *scientific answers*.
- **Suggested wording:**
  > "ReproScout provides an evidence-linked review workflow for prepared scientific projects. Recorded acceptance runs demonstrate links from candidate answers to original execution output, input and source-integrity checks, attributed reviews, and portable offline reports. Blocked attempts retain execution history and diagnostic evidence. Independent researcher usability and deployment on the intended host remain to be evaluated."
- **Next:**
  - 1–2 independent researchers each review 4–6 reports covering four kinds of case: supported, semantic mismatch, changed input, and blocked. Measure whether they find the evidence, whether they tell provenance apart from semantic support, how much help they need, and whether they reach a justified next action.
  - A clean install on the intended host: run 1 completed and 1 blocked project, review both, export, restart, then reopen the exports offline on another machine.

## Reviewer's priority for the next 4 days
1. P1: the independent-researcher review and the end-to-end demonstration on the intended host.
2. R2: the negative tests and the semantic re-adjudication.
3. R1: a fresh pilot, only if a genuinely prospective cohort can be prepared. Otherwise keep the non-finding.

These priorities match John's feedback point for point.
