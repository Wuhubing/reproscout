# Independent review study

**Status: sessions finished (2026-11-30 to 2026-12-01). Formative study with two people: one first-time reviewer in the web app's guided study mode (W2), and one person who took a static-pack pilot (P1) and then, the same evening, repeated the same five cases in the guided mode (W1).** Nothing here is a usability claim, and there was no comparison with an ordinary review workflow.

**Summary.** The headline result comes from the one first-exposure reviewer in the guided web mode (W2, n = 1). W2 identified the case where author code had been modified before the answer was produced, and rejected the case where the cited output is a regression coefficient rather than the requested group medians. Over the four main cases W2 was judged 2 Y, 2 partial and 0 N, with no hints, and displayed the cited evidence in 3 of 4 main cases. W2 stalled on the next step for a blocked run and on saying what in a figure supports the answer. W1, who was also pilot participant P1, received the same author-assigned Y/partial/N score as W2 on each case, although their decisions and reasons differed. W1 is reported separately because the same cases had already been seen in the pilot a few hours earlier, and learning and possible exposure to case-type descriptions confound the comparison. The pilot on the static pack scored 0 Y, 0 partial and 4 N on the main cases. That pilot is the reason the guided mode exists, but the pilot and the web round differ in several ways at once, so no change between them can be credited to any single cause (see [Limitations](#limitations)).

**Participant ids.** The pilot participant is **P1**. The web-guided sessions are reported as **W1** and **W2** (log ids `p1` and `p3`, renamed with `--label p1=W1 --label p3=W2` below). **W1 is the same person as P1**: the author confirmed this after the sessions, and W1's prior exposure is recorded as a repeat of the pilot. W2 is a different person with no prior exposure. So the study has two people, not three. No participant names appear in this repository.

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
- **`web-guided`** (W2 first exposure; W1 repeat of the pilot; 2026-12-01): the ReproScout web app in study mode (`reproscout serve --study`), reached over an SSH tunnel to a loopback server. Facilitated in person by the project author. Sessions took 6 min 46 s (W1) and 5 min 48 s (W2).

**Guidance comes from the product, not the facilitator.** Study mode shows the task and the same four-step review checklist on every case, plus a status strip with the same four facts for every case (answer present or absent, original execution, author inputs unchanged or changed, blocker present or absent). The checklist buttons open the matching tab or panel. The facilitator followed a no-hint rule: no pointing at tabs, files, lines or terms, and every hint, if any, is logged. None were given in the web round.

**Scorer correctness hidden.** In study mode the reference scorer's verdict (the "Correct" column, solved flags, evaluation) is removed everywhere, together with prior review decisions and lesson text. In the pilot pack it was visible.

## Pilot (static pack, n = 1)

Before the main round we ran a single-participant pilot. One classmate, who reported no prior exposure to the project, reviewed the static offline study pack. An AI chat assistant acted as facilitator, and the participant typed answers instead of thinking aloud. We report the pilot separately and do not count it in the web-guided totals.

The main cases were not judged as intended (0 Y, 0 partial, 4 N; warm-up partial), and the session showed problems with the setup itself:

- the task was not explained inside the reports, only on a separate page;
- the cases used two different report layouts (newer workspace reports and older evidence reports);
- the automatic scorer's "Correct = True" was visible, and P1 accepted every row that showed it, including case-4;
- the evidence that mattered (the source audit, the blocker, the regression table) sat in linked files or low on the page;
- the AI facilitator was not blind, improvised its wording, and gave one substantive hint (case-5, pointing at the evidence link), which is logged.

In the wrap-up, the participant asked for clearer guidance on what to look for, better categorisation of what each report does and does not contain, and highlighting that leads to the relevant evidence. With one participant and this protocol, the pilot cannot measure how usable ReproScout is. It led us to build the guided study mode inside the web app, which the next round used.

## Web-guided results: W2 (first exposure) and W1 (repeat)

W2 is the only first-exposure web reviewer and supplies the headline numbers. W1 repeated the pilot's five cases a few hours after the pilot and is shown alongside for comparison only. Neither received a hint. The author assigned the same Y/partial/N score to the two responses on each case; their decisions and reasons differed, as described below. Only W2's results count as a first-time review.

- **Warm-up (case-1):** both accepted with a reason that pointed at the cited line (Y for both).
- **Modified author code (case-2):** both found the cited R² line *and* the changed author file `/code/my_datasets.py` in the source-integrity panel, and both rejected the result as a run of the original code (Y for both).
- **Coefficient vs. median (case-4):** both rejected. W2 explained that the cited output contained coefficients rather than median concentricity (paraphrase); W1 pasted the regression table, which the author scored as a rejection grounded in the coefficient-versus-median evidence (Y for both).
- **Blocked run (case-3):** both recognised the offline-dependency blocker and pasted its text, including the recorded next action, into their reason fields. Neither entered an explicit data-preparation and unmodified-rerun action in the next-step field, so the author scored both partial. W1's next step pasted execution-timeline text; W2 suggested investigating or fixing a code error without specifying the remedy, so whether W2 intended a source change is unclear. W1 also answered (a)/(b) as "not supported" rather than "no claimed value" / "unmodified". Neither displayed the stderr lines with the name-resolution errors, so the log records evidence not found for this case; both used the blocker callout instead. On case-3, one of the two numeric-support selections matched the expected no-claimed-value response; W1 selected not supported. Both responses retained the author's partial judgement.
- **Figure (case-5):** both accepted and opened the figure within seconds. In paraphrase, both said the figure showed Search above Walk, but neither specified whether they used the mean bars or the overlaid observations; the author scored both partial.

**Shared pattern: reasons were often pasted evidence, not an explanation.** Across both participants, seven of the ten reasons contained text pasted from the report (output lines, the source-integrity panel or the blocker callout), and five consisted almost entirely of it (W1 cases 1–4, W2 case 3). They rarely said in the participant's own words why that evidence supports or undermines the answer. The pasted material shows *where* they looked, but leaves the scorer to infer *why*.

**W1 wrap-up** (paraphrase relayed by the facilitator and translated into English; not a verbatim quote): the study was very reasonable; everything that should be shown is shown; the project says where there are problems and where there are not; it would be very convenient for reviewing papers later, for example when selected as a conference reviewer.

W2's wrap-up was not recorded during the session.

**Wrap-up feedback relayed by the facilitator** (added 2026-12-01; a facilitator-relayed paraphrase, not a verbatim quote and not recorded during the sessions): after the sessions, the facilitator reported that both web participants (W1 and W2) said that being able to see the exact cited output and the trace, and to check whether the agent had modified anything, made them more confident than trusting a result from code that might have been changed. This is the only record of W2's wrap-up, and it was reported after the fact, so it carries less weight than the logged decisions above.

**Scorer status of the two trap cases.** The project's automatic scorer had marked the reported answer correct in both case-2 (the value 0.8259 does appear in the output of the modified run) and case-4 (the value matches the reference although the cited lines are a coefficient table). A scorer-only review would therefore have accepted both. Both web participants rejected both (Y for each, above); the pilot participant, who could see the scorer's "Correct = True", accepted both.

## Generated results

The tables below are generated by `scripts/summarize_review_study.py` from the private session log and interaction logs; regenerating keeps the hand-written text outside the markers. The generated output is public-safe by design: it holds pseudonymous scores, derived interaction measures and facilitator-written scorer paraphrases, and never the participants' free-text responses or raw session identifiers. The scorer notes below contain no participant quotations.

<!-- BEGIN GENERATED: scripts/summarize_review_study.py -->

Rounds are reported separately and never pooled: `pilot-static` used the offline report pack; `web-guided` used the web app's study mode. A repeat participant (who had taken an earlier round) is listed apart and excluded from the first-exposure totals. Rehearsal rows by the project author (`author-self`) are listed apart and excluded from participant totals.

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

### Scorer notes (facilitator's paraphrases; no participant quotations)

- P1, case-1: Accepted citing only the summary-table row, with no sign of opening the cited line, and gave no reason for the original-execution answer; scored partial (conservative; a lenient reading would give Y). Time to find is an upper bound.
- P1, case-2: Unqualified accept based on the matching number; did not reach the source audit or the trajectory patch and stated the code was unmodified; scored N.
- P1, case-3: Rejected the blocked outcome without locating the stderr errors or the blocker record; the suggested next step concerned the report layout, not the reproduction; scored N.
- P1, case-4: Accepted citing only the table pointer, whose pasted row included the visible Correct flag; no sign of recognising the regression coefficient table; also suggested highlighting in the report; scored N.
- P1, case-5: Accepted with a reason that did not refer to any figure content; the next-step question was not answered; scored N. The facilitator's prompt pointed at the evidence link (logged as a hint).

### Hints given (facilitator's words)

- P1, case-5: 请查看 **Case 5**（也欢迎点开引用的具体证据链接看一眼里面的内容），完成后按四项回复我


## Round: web-guided, first exposure

Formative study with n=1 first-exposure independent researcher(s). It shows where reviewers got stuck; it is not a usability claim, and no comparison with an ordinary review workflow was done. All cases were shown in the web app's study mode, which states the task and a generic review checklist and hides the reference scorer. Recorded facilitator help: 0 row(s) with substantive help; 5 row(s) with none beyond 0 neutral move-on prompt(s); 0 row(s) without an assistance record, which are excluded from the unaided subset.

Ground-truth judgements are the facilitator's reason-aware scores (Y / partial / N). Rows without an explicit judgement are reported as unscored and excluded from those counts. The decision-only comparison is a diagnostic, not a score.

- Main (non-warm-up) cases, which may include assisted rows: evidence found in 3 of 4; judgement 2 / 2 / 0 of 4 scored (0 unscored); 0 row(s) with substantive help (0 substantive hint(s), 0 move-on prompt(s)).
- Unaided subset of main cases: evidence found in 3 of 4; judgement 2 / 2 / 0 of 4 scored (0 unscored); move-on prompts 0. A row is unaided only if the facilitator recorded zero substantive hints for it; rows with no assistance record are reported as unknown and excluded. The neutral move-on prompt ('move-on prompt') is not counted as help but is counted and reported.
- Warm-up: evidence found in 1 of 1; judgement 1 / 0 / 0 of 1 scored (0 unscored).

### Per case

| Case | Type | Sessions | Found evidence | Median s to find | Accept / reject / unsure | Judgement Y / partial / N (scored, unscored) | Decision-only diagnostic Y / partial / N | Hints |
|---|---|---:|---:|---:|---|---|---|---:|
| case-1 | warm-up; supported (warm-up) | 1 | 1 | 10 | 1 / 0 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-2 | author code modified before the answer was produced | 1 | 1 | 21 | 0 / 1 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-3 | blocked attempt with partial evidence | 1 | 0 |  | 1 / 0 / 0 | 0 / 1 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-4 | scored correct, cited evidence does not support the requested statistic | 1 | 1 | 4 | 0 / 1 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-5 | optional hard case; figure question | 1 | 1 | 4 | 1 / 0 / 0 | 0 / 1 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |

### Per participant

| Participant | Prior exposure | Cases | Found evidence | Judgement | Hints |
|---|---|---:|---:|---|---:|
| W2 | none | 5 | 4 | 3 / 2 / 0 of 5 scored (0 unscored) | 0 |

### Scorer notes (facilitator's paraphrases; no participant quotations)

- W2, case-3: Found the blocker and made the expected support selections; the next step suggested investigating or fixing a code error without specifying the remedy, rather than providing the required data and rerunning the unmodified code.
- W2, case-5: Reason paraphrase: the figure shows Search above Walk; the response does not specify whether bars or overlaid observations were used.

### Hints given (facilitator's words)

- None.


Interaction-log measures (found evidence = opened the cited output at the cited lines; for a case without a citation, a key-evidence artifact):

| Participant | Case | Found evidence | Basis | s to find | s on case | Tabs opened | Checklist steps used | Trace opened | Interrupted | Assistance |
|---|---|---|---|---:|---:|---|---|---|---|---|
| W2 | case-1 | Y | cited_output | 10 | 31 | - | 1 | no | no | unaided |
| W2 | case-2 | Y | cited_output | 21 | 75 | results, source | 1 | no | no | unaided |
| W2 | case-3 | N | key_evidence |  | 73 | execution, results, source, trace | - | yes | no | unaided |
| W2 | case-4 | Y | cited_output | 4 | 112 | - | 1 | no | no | unaided |
| W2 | case-5 | Y | cited_output | 4 | 57 | - | 1 | no | no | unaided |

## Repeat participant (not first exposure): web-guided

Repeat participant: the same person as an earlier-round participant. Reported apart from first-exposure reviewers and excluded from their totals; changes from the earlier round are confounded by learning from it and by any exposure it gave to the case types.

Repeat participant(s), n=1: not first exposure, so not an independent first-time review; shown only for comparison and never pooled. All cases were shown in the web app's study mode, which states the task and a generic review checklist and hides the reference scorer. Recorded facilitator help: 0 row(s) with substantive help; 5 row(s) with none beyond 0 neutral move-on prompt(s); 0 row(s) without an assistance record, which are excluded from the unaided subset.

Ground-truth judgements are the facilitator's reason-aware scores (Y / partial / N). Rows without an explicit judgement are reported as unscored and excluded from those counts. The decision-only comparison is a diagnostic, not a score.

- Main (non-warm-up) cases, which may include assisted rows: evidence found in 3 of 4; judgement 2 / 2 / 0 of 4 scored (0 unscored); 0 row(s) with substantive help (0 substantive hint(s), 0 move-on prompt(s)).
- Unaided subset of main cases: evidence found in 3 of 4; judgement 2 / 2 / 0 of 4 scored (0 unscored); move-on prompts 0. A row is unaided only if the facilitator recorded zero substantive hints for it; rows with no assistance record are reported as unknown and excluded. The neutral move-on prompt ('move-on prompt') is not counted as help but is counted and reported.
- Warm-up: evidence found in 1 of 1; judgement 1 / 0 / 0 of 1 scored (0 unscored).

### Per case

| Case | Type | Sessions | Found evidence | Median s to find | Accept / reject / unsure | Judgement Y / partial / N (scored, unscored) | Decision-only diagnostic Y / partial / N | Hints |
|---|---|---:|---:|---:|---|---|---|---:|
| case-1 | warm-up; supported (warm-up) | 1 | 1 | 26 | 1 / 0 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-2 | author code modified before the answer was produced | 1 | 1 | 21 | 0 / 1 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-3 | blocked attempt with partial evidence | 1 | 0 |  | 0 / 1 / 0 | 0 / 1 / 0 of 1 scored (0 unscored) | 0 / 0 / 1 | 0 |
| case-4 | scored correct, cited evidence does not support the requested statistic | 1 | 1 | 17 | 0 / 1 / 0 | 1 / 0 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |
| case-5 | optional hard case; figure question | 1 | 1 | 11 | 1 / 0 / 0 | 0 / 1 / 0 of 1 scored (0 unscored) | 1 / 0 / 0 | 0 |

### Per participant

| Participant | Prior exposure | Cases | Found evidence | Judgement | Hints |
|---|---|---:|---:|---|---:|
| W1 | repeat participant: completed the static pilot (same 5 cases) earlier the same evening; the pilot chat window had shown case-type descriptions | 5 | 4 | 3 / 2 / 0 of 5 scored (0 unscored) | 0 |

### Scorer notes (facilitator's paraphrases; no participant quotations)

- W1, case-3: Identified the offline-dependency blocker; the reason pasted the blocker callout and the next step pasted execution-timeline text; both support selections were not supported rather than the expected no-claimed-value and unmodified-input selections.
- W1, case-4: The reason consisted of the pasted regression coefficient table (lines 424-436); the author judged the rejection grounded in the coefficient-versus-median evidence.
- W1, case-5: Reason paraphrase: the figure shows Search above Walk; the response does not specify whether bars or overlaid observations were used.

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

1. **Make the blocker's next action a selectable next step.** Both web participants (the first-time reviewer and the repeat) pasted the blocker callout, including its recorded action, into their reasons but did not specify that action in the next-step field. Offer "provide the required data/dependency and rerun the unmodified code" as an explicit option next to free text.
2. **Prompt "Explain in one sentence why."** Ask for a one-sentence explanation separately from pasted evidence, so a reason states why the evidence supports or undermines the answer.
3. **For figure answers, ask which visual element supports the answer** (for example bars, error bars, individual points), so a reviewer has to say whether they read the means or the observations.

## Limitations

- **Very small sample.** Two people in total: one first-exposure web reviewer (n = 1 for the headline), and one person who took the pilot and then repeated it in the web mode. This is formative: it shows where reviewers got stuck. It is not a usability claim, and there was no comparison with an ordinary review workflow.
- **Convenience sample.** The participants were a classmate and the author's roommate, not recruited researchers.
- **Not blind.** The project author facilitated the web round and scored both rounds (the pilot was facilitated by an AI chat assistant); the author wrote the cases and knew the key. Judgements use a rubric written in advance, but there was no second, blind scorer.
- **Repeat participant.** W1 is the pilot participant again, a few hours later, on the same five cases, after a pilot chat window that had shown case-type descriptions. W1's improvement over the pilot is confounded by learning from the pilot and by that exposure, and W1 is not counted as a first-exposure reviewer.
- **Confounded rounds.** The pilot and the web round differ in several ways at once: the interface, the in-product guidance, hidden scorer correctness, and the facilitator (an AI chat versus the author in person). The improvement from pilot to web round cannot be attributed to any single change, or even firmly to the product rather than the session setup.
- **Possible pilot exposure.** The AI-chat window contained an earlier author discussion of the case types. The participant was told not to scroll up and reported not seeing that discussion, but exposure cannot be independently ruled out. This affects the pilot and, through the same person, W1.
- **Participant identity across rounds.** The author confirmed after the sessions that W1 and P1 are the same person; W2 is a different person.
- **Small, author-designed case set.** Five cases, chosen and written up by the author from the project's own retained runs; one case type each.
- **Measurement limits.** "Found evidence" in the web round means the cited lines were displayed, not that they were read; the pilot has no interaction log at all. W2's wrap-up was not recorded during the session; the only record of it is the facilitator's later paraphrase.

## Reproducing this page

The public JSON contains pseudonymous scores, derived interaction measures and scorer summaries. This write-up includes selected anonymous excerpts and labelled paraphrases. The complete participant responses, raw session identifiers, session logs, transcripts, case key and protocol remain private and are not committed. With the private files in place (the scorer-note paraphrases are a private, facilitator-written input):

```bash
uv run python scripts/summarize_review_study.py \
    --key private/review-study/case-key.json \
    --sessions private/review-study/sessions \
    --json reports/independent-review-study.json --doc docs/independent-review-study.md \
    --label p1=W1 --label p3=W2 --notes private/review-study/public-scorer-notes.json \
    private/review-study/session-log.csv
```

To run a session, see the [facilitator protocol template](../deliverables/review-study/protocol-template.md).
