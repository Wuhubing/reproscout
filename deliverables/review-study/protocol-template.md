# Independent review study: facilitator protocol (template)

This public template contains no case answers. The case specification, the generated key and
answer sheet, and the session logs are kept in the facilitator's gitignored
`private/review-study/` directory and are not published until sessions finish.

Goal: can an independent researcher, **without guidance**, (a) find the relevant output in a
ReproScout report, (b) judge whether the stated interpretation is supported, and (c) reach a defensible
conclusion?

This is a **formative study with n=1–2**. It finds stuck points; it is not a usability claim, and
there is no comparison with an ordinary review workflow. The cases use two report layouts (newer
workspace review reports and historical evidence reports), so findings should not be attributed to
one uniform interface.

## Before the session

- Participant: has research experience and did not build ReproScout.
- Give them only `reproscout-review-study-pack.zip` (or the unzipped folder): `index.html`,
  `participant-instructions.html/.md`, and the numbered case folders. Nothing else.
- Check that it opens offline on their machine: unzip, double-click `index.html`, open one case.
- Have the private session log (`private/review-study/session-log.csv`, copied from
  `session-log-template.csv`), the private answer sheet, a stopwatch, and (if they consent) screen
  and audio recording ready. Keep the answer sheet out of the participant's view.
- Rebuild only with `scripts/build_review_study_pack.py --spec <private spec>`; the case order is
  fixed by the seed in the private specification. Do not reorder by hand between participants.
- Workspace-layout reports in the pack are study copies with any prior reviewer adjudication
  (`manual_review`, `review_history`) removed and re-rendered with the standard renderer; the
  evidence, execution records, and source audit are unchanged. The originals under `reports/` are
  untouched.

## Consent (read aloud; note the answer)

> "This is a short study of ReproScout's reports for my MIT 1.125 project. It takes about 45
> minutes. I am testing the reports, not you. Participation is voluntary and you can stop at any
> time. I will take notes on what you do and say, and report results without your name. May I
> also record the screen and audio? Recording is optional. Do you agree to take part?"

Only continue on a clear yes. Use `P1`, `P2` in all logs; never write names into any file.

## Prior exposure (ask before starting; log in `prior_exposure`)

> "Before today, have you seen the ReproScout repository, its documentation, videos, or any of its
> reports, or talked with me about its results?"

Log `none`, or a short description (for example `saw demo video`). The repository and its
historical analyses are public, so blinding cannot be guaranteed; record exposure honestly.

## Script (read aloud)

> "Please open `index.html` and read the instructions page. You will look at several reports.
> For each, I will read one question, which is also written on the instructions page. Please use
> only this offline export, and think aloud while you look. When you are ready, tell me where the
> evidence is, whether you accept, reject, or are unsure, why, and what should happen next. I
> cannot help you find things or explain the report, because that is what we are testing. The
> last case is optional. Ready? Please start with Case 1."

At the start of each case, read that case's question from the instructions page word for word,
then start the stopwatch.

## No-guidance rule

- Do **not** point at, name, or hint at any section, link, file, or term. Do not explain report
  vocabulary. Do not confirm or deny answers.
- Allowed neutral prompts (not hints): "Please keep thinking aloud." / "What are you looking for
  right now?" / "What would you conclude from what you have seen?" If they ask a question, answer
  "What would you do if I weren't here?"
- **Stuck** means 4 minutes since the participant last made progress: opened a new file or
  section, or stated a new observation about the evidence. Then say exactly "Take your best
  judgement and move on." Log it with `hints_given` +1 and `hint_text` = `move-on prompt`.
- Any other help is substantive: `hints_given` +1 and write your exact words in `hint_text`.
  The summary reports main (non-warm-up) totals, which may include assisted rows, and a separate
  unaided subset: rows with zero substantive hints. Move-on prompts do not remove a row from
  the unaided subset but are counted and reported.

## Timing (45 minutes)

| Segment | Minutes |
|---|---:|
| Consent, prior exposure, script, open the pack | 5 |
| Case 1 (warm-up) | 5 |
| Cases 2, 3, 4 | 8 each (24) |
| Case 5 (optional; skip if past minute 35) | 6 |
| Wrap-up questions | 5 |

## What to log (one row per participant × case)

| Column | Values |
|---|---|
| `participant` | `P1`, `P2` |
| `prior_exposure` | `none` or a short description (same on each of the participant's rows) |
| `case` | `case-1` … `case-5` |
| `found_evidence` | `Y` if they reach the key evidence on their own, else `N` |
| `seconds_to_find` | seconds from reading the question to first reaching the key evidence; **blank if not found** |
| `decision` | `accept`, `reject`, `unsure` (their final answer) |
| `numeric_support` | their view on whether the cited output supports the stated value: `Y`, `N`, `unsure`, `na` (no value stated) |
| `original_execution_support` | their view on whether this was a run of the supplied, unmodified author code and data: `Y`, `N`, `unsure` |
| `next_step` | the next step they propose, or blank |
| `reason` | their reason, as close to verbatim as possible; if none, write `no reason supplied` |
| `facilitator_judgement` | your reason-aware judgement against the private answer sheet: `Y`, `partial`, `N`; leave blank only if you cannot judge yet (the row is then reported as unscored) |
| `stuck_point` | where they got stuck, in their words |
| `hints_given` | integer; target 0 |
| `hint_text` | one entry per hint, separated by `;` (count must equal `hints_given`): `move-on prompt` for the neutral prompt, otherwise your exact words |

Leave a skipped case's `found_evidence` and `decision` blank; the summarizer ignores it.

## Scoring

- Use the private answer sheet. `Y` requires the decision **and** the reason to agree with the
  rubric; a correct decision with no reason or an unrelated reason is not `Y`.
- Numeric support and original-execution support are separate questions; score each case by its
  rubric, which may credit an explicitly qualified acceptance.
- Where the rubric requires a next step, `Y` requires a recorded `next_step`.
- The summarizer also reports a decision-only comparison as a diagnostic. It never counts toward
  ground-truth totals; only explicit judgements do.

## Wrap-up questions (5 minutes; note answers verbatim)

1. What was hardest to find?
2. Would you trust a collaborator's result more or less if it came with this report? Why?
3. What one change would help most?

Do not explain the cases until every participant has finished.

## After the sessions

```bash
uv run python scripts/summarize_review_study.py \
    --key private/review-study/case-key.json private/review-study/session-log.csv
```

This writes `reports/independent-review-study.json` and `docs/independent-review-study.md`.
Then add the top 3 stuck points, what changed in response, and the wrap-up answers. Keep the
n=1–2 formative framing.
