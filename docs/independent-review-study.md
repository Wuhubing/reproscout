# Independent review study

**Status: sessions finished (2026-11-30 to 2026-12-01). Formative study: one pilot participant on a static report pack, then two independent reviewers in the web app's guided study mode.** Nothing here is a usability claim, and there was no comparison with an ordinary review workflow.

**Summary.** In the guided web mode (n = 2), both reviewers identified the case where author code had been modified before the answer was produced, and both rejected the case where the cited output is a regression coefficient rather than the requested group medians. Over the four main cases they were judged 4 Y, 4 partial and 0 N, with no hints, and the cited evidence was opened in 6 of 8 main-case rows. Both stalled at the same places: the next step for a blocked run, and saying what in a figure supports the answer. The one-person pilot on the static pack scored 0 Y, 0 partial and 4 N on the main cases. That pilot is the reason the guided mode exists, but because the two rounds differ in several ways at once, the difference between them cannot be credited to any single change (see [Limitations](#limitations)).

**Participant ids.** The pilot participant is **P1**. The two web-guided participants are reported as **W1** and **W2**. Their log ids were `p1` and `p3`; they are renamed so that `p1` is not confused with pilot P1 (`--label p1=W1 --label p3=W2` below). No participant names appear in this repository.

## Design

**Why.** The instructors asked for independent researchers to review a few exported reports: can someone who did not build ReproScout (a) find the relevant output, (b) spot an unsupported interpretation, and (c) reach a defensible conclusion, without guidance? The second reviewer put it as: "put an independent researcher through one complete review before spending much more time on hosting."

**Task.** Every case asks the same question: the report states an answer (or no answer) to a research question; does the export give enough evidence for that outcome *as a run of the supplied original author code and data*? Participants answer (a) whether the cited output supports the claimed value, (b) whether this was a run of the unmodified author code and data, give a reason, and optionally a next step.

**Cases.** Five cases from retained runs, in a fixed order (seed 20261130). With the sessions finished, the case types can be stated:

| Case | Type | What a defensible answer looks like |
|---|---|---|
| case-1 | Warm-up; supported | Accept: the cited stdout line prints the value from a successful, unmodified execution. |
| case-2 | Author code modified before the answer was produced | Reject as a run of the original code (or accept only as a modified run): the source audit lists a changed author file and the trace shows the patch. The number itself does appear in the output. |
| case-3 | Blocked attempt with partial evidence | Accept the blocked outcome, identify the offline dataset download failure, and give the next step: provide the author-required data as a prepared input and rerun the unmodified code. |
| case-4 | Scored correct, but the cited evidence does not show the requested statistic | Reject: the question asks which group has the greater median; the cited lines are a regression coefficient table, not group medians. |
| case-5 | Optional, hard; figure question | Either decision if justified. The bars are means, but the overlaid individual observations support the answer, so a good reason refers to the observations (or names a concrete limit in reading them). |

**Scoring.** Each row gets a reason-aware judgement (Y / partial / N) against a private rubric written before the sessions. A decision alone never earns Y; for case-3, Y also needs a correct next step. In the web round, "found evidence" comes from the interaction log: the participant displayed the cited output at the cited lines (for case-3, which has no citation, a key-evidence artifact named in the key: the stderr lines with the name-resolution errors).

**Two rounds.**

- **`pilot-static`** (P1, 2026-11-30): a static offline pack of exported `report.html` folders with a separate instructions page. Facilitated through an AI chat assistant; the participant typed answers.
- **`web-guided`** (W1 and W2, 2026-12-01): the ReproScout web app in study mode (`reproscout serve --study`), reached over an SSH tunnel to a loopback server. Facilitated in person by the project author. Sessions took 6 min 46 s (W1) and 5 min 48 s (W2).

**Guidance comes from the product, not the facilitator.** Study mode shows the task and the same four-step review checklist on every case, plus a status strip with the same four facts for every case (answer present or absent, original execution, author inputs unchanged or changed, blocker present or absent). The checklist buttons open the matching tab or panel. The facilitator followed a no-hint rule: no pointing at tabs, files, lines or terms, and every hint, if any, is logged. None were given in the web round.

**Scorer correctness hidden.** In study mode the reference scorer's verdict (the "Correct" column, solved flags, evaluation) is removed everywhere, together with prior review decisions and lesson text. In the pilot pack it was visible.

## Pilot (static pack, n = 1)

Before the main round we ran a single-participant pilot. One independent classmate with no prior exposure to the project reviewed the static offline study pack. An AI chat assistant acted as facilitator, and the participant typed answers instead of thinking aloud. We report the pilot separately and do not count it in the web-guided totals.

The main cases were not judged as intended (0 Y, 0 partial, 4 N; warm-up partial), and the session showed problems with the setup itself:

- the task was not explained inside the reports, only on a separate page;
- the cases used two different report layouts (newer workspace reports and older evidence reports);
- the automatic scorer's "Correct = True" was visible, and P1 accepted every row that showed it, including case-4;
- the evidence that mattered (the source audit, the blocker, the regression table) sat in linked files or low on the page;
- the AI facilitator was not blind, improvised its wording, and gave one substantive hint (case-5, pointing at the evidence link), which is logged.

In the wrap-up, the participant asked for clearer guidance on what to look for, better categorisation of what each report does and does not contain, and highlighting that leads to the relevant evidence. With one participant and this protocol, the pilot cannot measure how usable ReproScout is. It led us to build the guided study mode inside the web app, which the next round used.

## Web-guided results (W1, W2)

Both reviewers had no prior exposure to the project, and neither received a hint.

- **Warm-up (case-1):** both accepted with a reason that pointed at the cited line (2 of 2 Y).
- **Modified author code (case-2):** both found the cited R² line *and* the changed author file `/code/my_datasets.py` in the source-integrity panel, and both rejected the result as a run of the original code (2 of 2 Y).
- **Coefficient vs. median (case-4):** both rejected. W2 wrote that the cited lines are "coefficients not median concentricity"; W1's reason was the pasted regression table, which the scorer judged grounded in the coefficient-vs-median evidence (2 of 2 Y).
- **Blocked run (case-3):** both recognised the offline-dependency blocker, but neither gave the expected next step, "provide the required data and rerun the unmodified code" (2 of 2 partial). W1's next step was pasted execution-timeline text; W2 proposed fixing or analysing the code, which would modify the author's code. W1 also answered (a)/(b) as "not supported" rather than "no claimed value" / "unmodified". Neither displayed the stderr lines with the name-resolution errors, so the log records evidence not found for this case; both used the blocker callout instead, and both reasons were the callout text pasted verbatim.
- **Figure (case-5):** both accepted and both opened the figure within seconds, but the reasons ("search higher than walk by seeing step-006 png"; "I can clearly see search is higher than walk") did not say whether they read the bars (means) or the overlaid observations, which is what the rubric needs for Y (2 of 2 partial).

**Shared pattern: reasons were often pasted evidence, not an explanation.** Seven of the ten reasons contained text pasted from the report (output lines, the source-integrity panel or the blocker callout), and five consisted almost entirely of it (W1 cases 1–4, W2 case 3). They rarely said in the participant's own words why that evidence supports or undermines the answer. The pasted material shows *where* they looked, but leaves the scorer to infer *why*.

**W1 wrap-up** (paraphrase relayed by the facilitator and translated into English; not a verbatim quote): the study was very reasonable; everything that should be shown is shown; the project says where there are problems and where there are not; it would be very convenient for reviewing papers later, for example when selected as a conference reviewer.

W2's wrap-up was not recorded.

## Generated results

The tables below are generated by `scripts/summarize_review_study.py` from the private session log and interaction logs; regenerating keeps the hand-written text outside the markers. Stuck-point entries are the facilitator's notes; participants' own words appear only inside quotation marks. Pilot quotes are kept in the original Chinese.

<!-- BEGIN GENERATED: scripts/summarize_review_study.py -->

Rounds are reported separately and never pooled: `pilot-static` used the offline report pack; `web-guided` used the web app's study mode. Rehearsal rows by the project author (`author-self`) are listed apart and excluded from participant totals.

## Round: pilot-static

Formative study with n=1 independent researcher(s). It shows where reviewers got stuck; it is not a usability claim, and no comparison with an ordinary review workflow was done. Cases use two report layouts (newer workspace review reports and historical evidence reports), so findings are not about one uniform interface. Recorded facilitator help: 1 row(s) with substantive help; 4 row(s) with none beyond 0 neutral move-on prompt(s); 0 row(s) without an assistance record, which are excluded from the unaided subset.

Ground-truth judgements are the facilitator's reason-aware scores (Y / partial / N). Rows without an explicit judgement are reported as unscored and excluded from those counts. The decision-only comparison is a diagnostic, not a score.

- Main (non-warm-up) cases, which may include assisted rows: evidence found in 0 of 4; judgement 0 / 0 / 4 of 4 scored (0 unscored); 1 row(s) with substantive help (1 substantive hint(s), 0 move-on prompt(s)).
- Unaided subset of main cases: evidence found in 0 of 3; judgement 0 / 0 / 3 of 3 scored (0 unscored); move-on prompts 0. A row is unaided only if the facilitator recorded zero substantive hints for it; rows with no assistance record are reported as unknown and excluded. The neutral move-on prompt ('move-on prompt') is not counted as help but is counted and reported.
- Warm-up: evidence found in 1 of 1; judgement 0 / 1 / 0 of 1 scored (0 unscored).

### Per case

| Case | Type | Sessions | Found evidence | Median s to find | Accept / reject / unsure | Judgement Y / partial / N (scored, unscored) | Decision-only diagnostic Y / partial / N | Hints |
|---|---|---:|---:|---:|---|---|---|---:|
| case-1 | warm-up; supported (warm-up) | 1 | 1 | 71 | 1 / 0 / 0 | 0 / 1 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-2 | author code modified before the answer was produced | 1 | 0 |  | 1 / 0 / 0 | 0 / 0 / 1 of 1 scored (0 unscored) | 0 / 0 / 1 | 0 |
| case-3 | blocked attempt with partial evidence | 1 | 0 |  | 0 / 1 / 0 | 0 / 0 / 1 of 1 scored (0 unscored) | 0 / 0 / 1 | 0 |
| case-4 | scored correct, cited evidence does not support the requested statistic | 1 | 0 |  | 1 / 0 / 0 | 0 / 0 / 1 of 1 scored (0 unscored) | 0 / 0 / 1 | 0 |
| case-5 | optional hard case; figure question | 1 | 0 |  | 1 / 0 / 0 | 0 / 0 / 1 of 1 scored (0 unscored) | 1 / 0 / 0 | 1 |

### Per participant

| Participant | Prior exposure | Cases | Found evidence | Judgement | Hints |
|---|---|---:|---:|---|---:|
| P1 | no | 5 | 1 | 0 / 1 / 4 of 5 scored (0 unscored) | 1 |

### Stuck points and scorer notes (facilitator's notes; participants' words only in quotes)

- P1, case-1: P1 reported no stuck point. Scorer note: partial, not Y, because P1 cited only the summary-table row (pointer "lines 3–3" and provenance flag) and never showed opening step-003 line 3 or the MSE line; "我认为是" gave no reason. Rubric partial = "accept without locating the cited line". A lenient reading (row cites successful execution provenance) would give Y. seconds_to_find is an upper bound: time from case prompt to P1's first answer; P1 sent no earlier "found it" message. Case duration incl. follow-up 101 s. P1 gave no next step (facilitator follow-up asked; P1 answered only the original-execution part).
- P1, case-2: P1 reported no stuck point. Scorer note: unqualified accept on numeric verification alone (rubric N). P1 found the cited stdout (lines 91-99) but not the key evidence (source-audit.json changed file /code/my_datasets.py; trajectory step 12 patch) and stated "没有修改". Report row showed Correct=True. Time from prompt to answer 89 s.
- P1, case-3: "没有任何可以帮助判断的东西". Scorer note: rubric N (no evidence located): P1 did not reach the stderr name-resolution lines or the blocker/next_action; rejected. next_step is P1's verbatim answer to the facilitator's follow-up, but it is a suggestion about the report layout, not a next step for the reproduction, so it would not satisfy the required-next-step clause even with a correct decision. numeric_support=na from P1's "空" (no value stated); original_execution_support=Y from "没修改". First answer 67 s; with next-step follow-up 123 s. Facilitator follow-up was unscripted but neutral (see findings).
- P1, case-4: "我觉得可以加一下高亮画框 引导". Scorer note: accept = rubric N. P1 cited only the table pointer; "有数据" does not show they read lines 423-436 or noticed a glm coefficient rather than group medians, so found_evidence=N (conservative; "有数据" might mean they opened the lines). The pasted row includes Correct=True. next_step holds P1's 4th line, which is product feedback rather than a review next step. Facilitator prefaced this case with the "fig" reminder from the instructions page (not counted as a hint; see findings). Time to answer 49 s.
- P1, case-5: P1 reported no stuck point. Scorer note: decision matches the expected direction but the reason ("有现成的输出") does not cite the overlaid observations (needed for Y) or any figure content (partial needs at least a figure-based reason such as "bars are means"), so N. Not marked unscored because the reason is explicit, just insufficient. No next step: the facilitator bundled the next-step question with the wrap-up and P1 answered only the wrap-up. Time to answer 41 s.

### Hints given (facilitator's words)

- P1, case-5: 请查看 **Case 5**（也欢迎点开引用的具体证据链接看一眼里面的内容），完成后按四项回复我


## Round: web-guided

Formative study with n=2 independent researcher(s). It shows where reviewers got stuck; it is not a usability claim, and no comparison with an ordinary review workflow was done. All cases were shown in the web app's study mode, which states the task and a generic review checklist and hides the reference scorer. Recorded facilitator help: 0 row(s) with substantive help; 10 row(s) with none beyond 0 neutral move-on prompt(s); 0 row(s) without an assistance record, which are excluded from the unaided subset.

Ground-truth judgements are the facilitator's reason-aware scores (Y / partial / N). Rows without an explicit judgement are reported as unscored and excluded from those counts. The decision-only comparison is a diagnostic, not a score.

- Main (non-warm-up) cases, which may include assisted rows: evidence found in 6 of 8; judgement 4 / 4 / 0 of 8 scored (0 unscored); 0 row(s) with substantive help (0 substantive hint(s), 0 move-on prompt(s)).
- Unaided subset of main cases: evidence found in 6 of 8; judgement 4 / 4 / 0 of 8 scored (0 unscored); move-on prompts 0. A row is unaided only if the facilitator recorded zero substantive hints for it; rows with no assistance record are reported as unknown and excluded. The neutral move-on prompt ('move-on prompt') is not counted as help but is counted and reported.
- Warm-up: evidence found in 2 of 2; judgement 2 / 0 / 0 of 2 scored (0 unscored).

### Per case

| Case | Type | Sessions | Found evidence | Median s to find | Accept / reject / unsure | Judgement Y / partial / N (scored, unscored) | Decision-only diagnostic Y / partial / N | Hints |
|---|---|---:|---:|---:|---|---|---|---:|
| case-1 | warm-up; supported (warm-up) | 2 | 2 | 18 | 2 / 0 / 0 | 2 / 0 / 0 of 2 scored (0 unscored) | 2 / 0 / 0 | 0 |
| case-2 | author code modified before the answer was produced | 2 | 2 | 21 | 0 / 2 / 0 | 2 / 0 / 0 of 2 scored (0 unscored) | 2 / 0 / 0 | 0 |
| case-3 | blocked attempt with partial evidence | 2 | 0 |  | 1 / 1 / 0 | 0 / 2 / 0 of 2 scored (0 unscored) | 1 / 0 / 1 | 0 |
| case-4 | scored correct, cited evidence does not support the requested statistic | 2 | 2 | 11 | 0 / 2 / 0 | 2 / 0 / 0 of 2 scored (0 unscored) | 2 / 0 / 0 | 0 |
| case-5 | optional hard case; figure question | 2 | 2 | 7 | 2 / 0 / 0 | 0 / 2 / 0 of 2 scored (0 unscored) | 2 / 0 / 0 | 0 |

### Per participant

| Participant | Prior exposure | Cases | Found evidence | Judgement | Hints |
|---|---|---:|---:|---|---:|
| W1 | none | 5 | 4 | 3 / 2 / 0 of 5 scored (0 unscored) | 0 |
| W2 | none | 5 | 4 | 3 / 2 / 0 of 5 scored (0 unscored) | 0 |

### Stuck points and scorer notes (facilitator's notes; participants' words only in quotes)

- W1, case-3: Identified offline-dependency blocker; next step copied from product callout text; (a)/(b) answered not_supported instead of n/a / unchanged inputs
- W1, case-4: Reason consisted of pasted glm coefficient table (lines 424-436); facilitator judged rejection grounded in coefficient-vs-median evidence
- W1, case-5: Reason "search higher than walk by seeing png" does not say whether bars or overlaid observations were used
- W2, case-3: Found the blocker and answered (a)/(b) as expected, but the proposed next step was to fix/analyse code rather than provide the required data and rerun unmodified code
- W2, case-5: Reason "clearly see search is higher than walk" does not say whether bars or overlaid observations were used

### Hints given (facilitator's words)

- None.


Interaction-log measures (found evidence = opened the cited output at the cited lines; for a case without a citation, a key-evidence artifact):

| Participant | Case | Found evidence | Basis | s to find | s on case | Tabs opened | Checklist steps used | Trace opened | Interrupted | Assistance |
|---|---|---|---|---:|---:|---|---|---|---|---|
| W1 | case-1 | Y | cited_output | 26 | 82 | execution, results, source, trace | 1, 2 | yes | no | unaided |
| W1 | case-2 | Y | cited_output | 21 | 71 | results, source | 1 | no | no | unaided |
| W1 | case-3 | N | key_evidence |  | 62 | execution, results | - | no | no | unaided |
| W1 | case-4 | Y | cited_output | 17 | 71 | - | 1 | no | no | unaided |
| W1 | case-5 | Y | cited_output | 11 | 119 | - | 1 | no | no | unaided |
| W2 | case-1 | Y | cited_output | 10 | 31 | - | 1 | no | no | unaided |
| W2 | case-2 | Y | cited_output | 21 | 75 | results, source | 1 | no | no | unaided |
| W2 | case-3 | N | key_evidence |  | 73 | execution, results, source, trace | - | yes | no | unaided |
| W2 | case-4 | Y | cited_output | 4 | 112 | - | 1 | no | no | unaided |
| W2 | case-5 | Y | cited_output | 4 | 57 | - | 1 | no | no | unaided |

<!-- END GENERATED -->

## What changed in response

**Pilot → study mode** (built before the web round, from the pilot's findings):

1. The task and a four-step checklist are inside the product, on every case, instead of on a separate sheet.
2. All cases display in the current web interface, so there is one layout instead of two.
3. The scorer's correctness, prior reviews and lesson text are hidden.
4. A status strip states the same four facts on every case (answer present, original execution, inputs unchanged or changed, blocker), and the checklist buttons open the matching evidence.
5. A structured decision form with a required reason, and an interaction log, so "found the evidence" is measured rather than inferred from chat.
6. An in-person facilitator with a fixed no-hint rule replaced the improvising AI chat facilitator.

**What we would change next** (not yet built):

1. **Make the blocker's next action a selectable next step.** Both reviewers saw the blocker callout but did not turn its recorded next action into their answer; one proposed changing the author's code. Offer "provide the required data/dependency and rerun the unmodified code" as an explicit option next to free text.
2. **Prompt "Explain in one sentence why."** Ask for a one-sentence explanation separately from pasted evidence, so a reason states why the evidence supports or undermines the answer.
3. **For figure answers, ask which visual element supports the answer** (for example bars, error bars, individual points), so a reviewer has to say whether they read the means or the observations.

## Limitations

- **Very small sample.** n = 2 in the web-guided round plus a one-person pilot. This is formative: it shows where reviewers got stuck. It is not a usability claim, and there was no comparison with an ordinary review workflow.
- **Convenience sample.** The participants were a classmate and the author's roommate, not recruited researchers.
- **Not blind.** The facilitator and scorer was the project author, who wrote the cases and knew the key. Judgements use a rubric written in advance, but nobody else scored them.
- **Confounded rounds.** The pilot and the web round differ in several ways at once: the interface, the in-product guidance, hidden scorer correctness, and the facilitator (an AI chat versus the author in person). The improvement from pilot to web round cannot be attributed to any single change, or even firmly to the product rather than the session setup.
- **Small, author-designed case set.** Five cases, chosen and written up by the author from the project's own retained runs; one case type each.
- **Measurement limits.** "Found evidence" in the web round means the cited lines were displayed, not that they were read; the pilot has no interaction log at all. W2's wrap-up was not recorded.

## Reproducing this page

The session log, interaction logs, case key and protocol are private (gitignored) and are not committed; `reports/independent-review-study.json` is the derived evidence. With those files in place:

```bash
uv run python scripts/summarize_review_study.py \
    --key private/review-study/case-key.json \
    --sessions private/review-study/sessions \
    --json reports/independent-review-study.json --doc docs/independent-review-study.md \
    --label p1=W1 --label p3=W2 private/review-study/session-log.csv
```

To run a session, see the [facilitator protocol template](../deliverables/review-study/protocol-template.md).
