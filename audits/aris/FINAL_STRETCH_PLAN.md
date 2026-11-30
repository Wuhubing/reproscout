# Final Stretch Plan: Feedback × ARIS Audit (2026-11-29 → 2026-12-03)

**Deadlines** (from John and Abel's email): the final video is due by class time on **Thu Dec 3**, and the repository by **6 pm on Dec 3**. The presentation format is the same as the midpoint: they play the video and then ask questions. Volunteers can present on Tue Dec 1.

**Recommendation:** do **not** volunteer for Dec 1. The most valuable item below is the independent-review study, and it needs Mon–Tue to run.

---

## 1. What the feedback asks for, and what the audit chain says

| # | Feedback (John + the second reviewer) | Audit evidence | Status |
|---|---|---|---|
| F1 | One clean end-to-end **install + review on the intended deployment host**, including a **blocked reproduction with useful partial evidence** | result-to-claim P1: parts exist separately (v10 acceptance, v9 export, the blocked workspace run `capsule-0940461`), but no single combined run on the intended host. README: "Public execution hosting is pending a server." | **Gap** |
| F2 | **Independent researchers** review a small set of reports. Measure whether they find the output, spot an unsupported interpretation, and reach a defensible conclusion | kill-argument P3: **critical, still unresolved**. P4 (effort and errors): major. The second reviewer: "put an independent researcher through one complete review **before spending much more time on hosting**." | **Top gap** |
| F3 | Keep the **product contribution separate** from the historical lesson experiments. Do not present the comparisons as isolating a lesson effect | result-to-claim R1 = **no**. paper-claim-audit FAIL: `README.md:187` ("derived only from development runs") and `:188` ("same … tools") are false for v5/v6 | **Text fix needed** |
| Strength | Citations in the portable report open the retained output; inputs are inspectable outside the app | P1 = yes; R2 = yes, within its scope | Keep this central in the video |

The two pieces of feedback agree on priority: **F2 first, then F1, with F3 as a quick text fix.** If F1 and F2 compete for time, F2 wins, because the second reviewer said explicitly to do it before more hosting work.

---

## 2. Work plan

### Sun Nov 29 (today): text fixes and study preparation
- [ ] **F3: rewrite the lesson framing.** Use the result-to-claim wording:
  - `README.md:186–189`: replace with the R1 non-finding paragraph and say v6 B had different tools.
  - Move the v0.6 A/B block below a heading such as "Historical research: lesson experiments (does not isolate a lesson effect)".
  - Make the top of the README product-only, using the P1 wording.
  - `docs/project-overview.md:89`: same fix.
- [ ] **Paper-claim-audit fixes:**
  - "thirty run-level successes" → "thirty B runs" (`docs/controller-comparison.md:70`, `docs/lessons-analysis.md:86`).
  - `README.md:180`: stale "31 software tests and 13 checks". Rerun `uv run pytest` and put in the real count.
  - `docs/results.md:126`: label the histogram as diagnosis labels.
- [ ] **Experiment-audit quick fixes:**
  - `docs/research-references.md:47`: change "loaded after execution" to "loaded before launch, never passed to the agent".
  - Re-adjudicate the two B1 median annotations in `semantic-review-v6.json` (capsule-1724988).
- [ ] **Recruit 2 independent researchers.** Classmates outside the project, lab-mates, or a TA all count. Book 45 minutes each for Mon or Tue.
- [ ] Build the study pack (see §3).

### Mon Nov 30: independent review sessions (F2)
- [ ] Run 1–2 sessions using the protocol in §3. Record the screen if participants consent. **Do not guide them.**
- [ ] Log, for each task: time, success (Y/N), the moment they got stuck, and the conclusion they reached.
- [ ] Fix only the single biggest blocker they hit, if it is small.

### Tue Dec 1: end-to-end run on the intended host (F1)
- [ ] Decide which host is "intended". If a public server is still unavailable, **declare the intended host = a clean, fresh machine or VM following the README**, and say so honestly.
- [ ] Do a clean clone and follow the README step by step: `uv sync --locked`, `doctor`, `serve`. Upload **one completed project** (diabetes) and **one blocked project** (capsule-0940461), save a review for each, export both, restart, and reopen the exports offline on a second machine.
- [ ] Commit the result as `reports/intended-host-acceptance-v11.json` together with a short `docs/intended-host-walkthrough.md`. Generate the values with a script; do not hardcode them (an experiment-audit finding).

### Wed Dec 2: write-up and video
- [ ] `docs/independent-review-study.md`: results table plus what changed. **Call it a formative study (n=1–2)**, not proof of usability.
- [ ] Update the README "Limitations" section with the remaining gaps: P4 (effort and error measured only for n=1–2), and no fresh-cohort lesson test.
- [ ] Final video, about 4–5 min:
  1. The problem.
  2. Product walkthrough (the citation opens the retained output).
  3. **Blocked run with partial evidence.**
  4. **Independent reviewer findings.**
  5. Honest scope, including one sentence on the lesson non-finding.
- [ ] Regenerate the narration with the existing Qwen workflow.

### Thu Dec 3: submit
- [ ] Upload the video before class. Final repo commit and tag (e.g. `v1.0.0`) before 6 pm.
- [ ] Optional: rerun `/paper-claim-audit` on the edited README and docs to confirm the 3 FAILs are cleared.

**Deferred** (put in the "Future work" section; out of scope for 4 days):
- a fresh-cohort lesson experiment with fixed tools and budget (R1);
- freezing reference-answer digests and conformance tests against the official scorer;
- 12–15 negative tests of the enforcement boundary (R2).

These are worth a single line in the video.

---

## 3. Independent review study pack (F2)

**Goal (from John):** can an independent researcher (a) find the relevant output, (b) identify an unsupported interpretation, and (c) reach a defensible conclusion, all **without guidance**?

**Participants:** 1–2 people with research experience who did not build ReproScout.
**Material:** the offline exported reports only (`report.html` folders). No app access and no explanation from you beyond the task sheet.

| Case | Report | What the reviewer should be able to find | Ground truth for scoring |
|---|---|---|---|
| A. Supported | `reports/workspace-runs/20261119T035641056702Z-sklearn-diabetes-ols-102-run-A1/` | The cited stdout gives the MSE and coefficients; the inputs are unchanged | Accept |
| B. Scored correct, interpretation unsupported | `reports/runs/20261118T181920236436Z-capsule-1175539-run-B2/` | The answer cites an adjusted regression coefficient, but the question asks about group medians | Reject the interpretation, even though the scorer accepted it (`docs/lessons-analysis.md:84`) |
| C. Changed inputs | `reports/runs/20261118T190037740789Z-capsule-3262218-run-B2/` | The source audit shows changed inputs, and the provenance status is "violated" | Do not accept as an original reproduction |
| D. Blocked, with partial evidence | `reports/workspace-runs/20261119T025816155426Z-capsule-0940461-run-A1/` | `blocker.json`, the stderr, the unchanged-input check, and the proposed next action | Identify the blocker and a justified next step |
| E. Hard case (optional) | `reports/runs/20261118T174126892319Z-capsule-1724988-run-B1/` | A question about medians where the plot markers are mean ± SE | Either answer is acceptable if justified. This case is ambiguous even for the auditor. |

**Order:** randomize B, C, and D after A. A is the warm-up.

**For each case, ask the participant one question:**
> "This report claims the answer to Q is X. Find the evidence for it. Do you accept the claim? Why or why not?"

**What to record per case:**
- found the evidence (Y/N);
- time to find it;
- accept / reject / unsure, plus their reason;
- whether the decision matches the ground truth above;
- where they got stuck, in their words;
- any help given. The target is none, so note every hint you give.

**Wrap-up questions (5 min):**
1. What was hardest to find?
2. Would you trust a collaborator's result more or less if it came with this report?
3. What one change would help most?

**Reporting:** a table per case and per participant. List the top 3 stuck points and what you changed in response. Be explicit that n=1–2 is formative, not a usability claim, and that a comparison with an ordinary workflow was not done.

---

## 4. Suggested scope sentence for the README and video (from the audit chain)

> "ReproScout provides an evidence-linked review workflow for prepared scientific projects. Recorded acceptance runs demonstrate links from candidate answers to original execution output, input and source-integrity checks, attributed reviews, and portable offline reports. Blocked attempts retain execution history and diagnostic evidence. [A formative review with N independent researchers found …]. Earlier lesson experiments did not establish that failure-derived lessons improve reproduction success and are kept as historical research."
