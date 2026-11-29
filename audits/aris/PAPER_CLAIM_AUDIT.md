# Paper Claim Audit Report

**Date**: 2026-11-29
**Skill**: ARIS `/paper-claim-audit` (layer 3 of the audit chain)
**Auditor**: Codex MCP, requested model `gpt-6-astra`, reasoning `ultra`. It ran in a fresh read-only thread with zero context (`01a22997-7e3a-7f91-8536-a7d25fa4c8c1`) and was not given any prior audit output.
**"Paper"**: the claim-bearing Markdown documentation: `README.md`, `docs/results.md`, `docs/controller-comparison.md`, `docs/first-delivery.md`, `docs/ab-interpretation-v6.md`, `docs/lessons-analysis.md`.
**Evidence**: raw JSON results, freezes, configs, and per-run `summary.json` files. The full list is in `PAPER_CLAIM_AUDIT.json`.
**Full reviewer ledger**: 213 claim rows, saved verbatim in `PAPER_CLAIM_AUDIT.raw.md`.

## Overall Verdict: FAIL

Under this skill's decision table, any material mismatch means FAIL. The reviewer found three, all in the narrative text. None of them is a wrong headline number.

## Claims verified (tabulated rows)
- exact_match: 85
- rounding_ok: 10
- ambiguous_mapping: 26
- missing_evidence: 29
- number_mismatch: **1**
- config_mismatch: **1**
- scope_overclaim: **1**

Most `missing_evidence` rows come from the audit's deliberately narrow evidence set. Examples are the video duration, GitHub Actions records, sandbox flags, test counts, and the MSE value. That status means the JSON files listed did not establish the claim. **It does not mean the claim is false.** Many of these claims are backed by source code or by other report files that were deliberately not given to this zero-context auditor.

**What reconciles:** all 309 retained formal attempts in v1–v6 match their `summary.json` files. The reviewer also found no best-repeat cherry-picking, no rounding drift, and no wrong deltas. All core outcome counts, costs, times, paired comparisons, and transition arithmetic reconcile.

## Issues Found

### [FAIL] Claim #173: wrong denominator wording
- **Location**: `docs/controller-comparison.md:70`, `docs/lessons-analysis.md:86`
- **Paper says**: "…a different denominator from the thirty run-level successes."
- **Evidence shows**: B had 30 runs and 20 of them succeeded (`reports/fidelity-outcomes-v6.json`).
- **Status**: number_mismatch
- **Fix**: change "thirty run-level successes" to "thirty B runs".

### [FAIL] Claim #41: same-tools claim is false for v6
- **Location**: `README.md:188`
- **Paper says**: "A and B use the same model, tools, budget, and task inputs."
- **Evidence shows**: in `experiments/prepared-v6/freeze.json`, B's capabilities and submission enforcement were explicitly changed.
- **Status**: config_mismatch
- **Fix**: state that model, budget, and tasks are shared, and that v6 B has restricted execution tools and typed submission enforcement.

### [FAIL] Claim #40: "derived only from development runs"
- **Location**: `README.md:187`
- **Evidence shows**: the v5 and v6 freezes record revisions that were informed by the test set.
- **Status**: scope_overclaim
- **Fix**: label this sentence as the *original* plan, and say that the v5 and v6 lessons were revised after exposure to test outcomes.

### [WARN] Claim #39: stale test count
- **Location**: `README.md:180`
- **Paper says**: "The release passes 31 software tests and 13 deterministic environment checks."
- **Evidence shows**: the later validation records show 48, 56, and 65 tests. The repository currently has 65 `test_` functions.
- **Fix**: update the sentence to the current count from an actual `pytest` run, or tie it to a specific release.

### [WARN] Claim #73: diagnosis histogram
- **Location**: `docs/results.md:126`
- **Evidence shows**: 7 runs labelled budget_exhausted, but only 3 call-cap failures at the top level. The totals (60 runs, 44 solved) match.
- **Fix**: say these are diagnosis labels, not termination causes.

### [WARN] Claims #56–59: language and modality subgroups
- **Location**: `docs/results.md:28–31`
- **Evidence shows**: the result files contain no mapping from task to language or modality.
- **Fix**: link to the manifest that supplies the labels.

## Suggested additions so a future rerun passes
- Add a single evidence pointer for the claims about the GitHub Actions run, the diabetes MSE, and the video, e.g. `reports/actions-acceptance/` and the online run's stdout.
- Replace any hardcoded counts with values a script generates.

*The `/render-html` view was skipped because it is non-blocking. The Markdown and JSON files are canonical.*
