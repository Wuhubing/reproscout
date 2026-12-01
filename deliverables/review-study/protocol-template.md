# Independent review study: facilitator protocol (template)

This public template contains no case answers. The case specification, the generated key and
answer sheet, the study workspace, and the session logs are kept in the facilitator's gitignored
`private/review-study/` directory and are not published until sessions finish.

Goal: can an independent researcher, **without guidance**, (a) find the relevant output in a
ReproScout report, (b) judge whether the stated interpretation is supported, and (c) reach a defensible
conclusion?

This is a **formative study with n=1–2**. It finds stuck points; it is not a usability claim, and
there is no comparison with an ordinary review workflow.

## Rounds

| Round | Material | Status |
|---|---|---|
| `pilot-static` | Offline report pack (`reproscout-review-study-pack.zip`), two report layouts, instructions on a separate sheet | P1 pilot. Kept for the record; reported separately. |
| `web-guided` | The ReproScout web app in **study mode** (`reproscout serve --study`) | All new sessions. |

The pilot showed that participants did not know the task when it lived on a separate sheet, that
two report templates confused them, and that a visible scorer result ("correct") anchored them.
Study mode therefore puts the task and a generic checklist inside the product, shows all cases in
the current web interface, and hides the reference scorer everywhere. The product, not the
facilitator, provides guidance: the same task text, checklist, and status overview for every case.

## What study mode shows and hides

- **Start page:** the participant's role and task, the four-step review checklist (identical for
  every case), the consent line, a think-aloud note, and a participant-code field.
- **Each case:** the question and the claimed answer (or "No answer") at the top; a status overview
  with the same four facts for every case (answer present/absent, original execution, author inputs
  unchanged/changed with a count, blocker present/absent); the checklist with buttons that open the
  matching tab or panel; the evidence inspector, execution timeline and recorded tool steps, source
  integrity, blocker callout, and full trace.
- **Decision form:** (a) is the claimed value supported by the cited output (Supported / Not
  supported / Uncertain / Not applicable — no claimed value), and (b) is this a run of the
  supplied, unmodified author code and data (Supported / Not supported / Uncertain); a required
  reason; an optional next step. The same options appear for every case. Drafts survive tab
  switches. Saving moves to the next case. The optional last case can be skipped.
- **Hidden:** the scorer's correctness (no Correct column, solved flags, evaluation, or "scored"
  label), loaded lessons (the tab, the snapshots, and the lesson text inside the full trace), A/B
  experiment pages, export, prior reviewer decisions, and all
  run-starting and editing actions.
- **Interaction log:** a JSONL file per session under
  `private/review-study/sessions/<participant>/` (gitignored) on the facilitator host that runs the
  server (with the SSH tunnel, that is not the participant's laptop). It records case start and
  submit times, resumptions, tabs and panels opened, every displayed evidence artifact with its
  selected lines, and the submitted answers. It is not sent to any other service.

## Before the session (facilitator host)

Build the study workspace once (it is regenerated from the private specification; the case order
is fixed by its seed, so do not reorder by hand):

```bash
uv run python scripts/build_review_study_workspace.py \
    --spec private/review-study/case-spec.json --out private/review-study/workspace
```

Start study mode on the loopback interface only (it never binds to other interfaces):

```bash
uv run reproscout serve --study private/review-study/workspace --port 8765
```

The server prints `Study mode: N cases; log .../private/review-study/sessions`. Leave it running for
the session and stop it with Ctrl-C afterwards. Decisions are written only to the log, never into
the workspace, so the same workspace serves every participant.

## Participant laptop: SSH tunnel

On the participant's machine (or the laptop you hand them), open a terminal and run:

```bash
ssh -L 8765:127.0.0.1:8765 <user>@<facilitator-host>
```

Keep that terminal open, then open **http://127.0.0.1:8765** in a fresh browser window. Use port
8765 on both ends and `127.0.0.1` or `localhost` in the address: the server accepts only those
loopback Host and Origin values. Check that the start page appears before the participant arrives.

Have ready: the private answer sheet (out of the participant's view), the facilitator log
(`private/review-study/session-log.csv`, from `session-log-template.csv`), and, if they consent,
screen and audio recording. No stopwatch is needed: times come from the interaction log.

## Consent (read aloud; note the answer)

> "This is a short study of ReproScout for my MIT 1.125 project. It takes about 45 minutes. I am
> testing the product, not you. Participation is voluntary and you can stop at any time. I will take
> notes on what you do and say, and the app keeps a local log of what you open and answer, under a
> code, not your name. I will report results without your name. May I also record the screen and
> audio? Recording is optional. Do you agree to take part?"

Only continue on a clear yes. Use codes `P2`, `P3`, … for participants and `author-self` for your
own rehearsal; never write names into any file. The summarizer keeps `author-self` separate from
independent participants.

## Prior exposure (ask before starting; log in `prior_exposure`)

> "Before today, have you seen the ReproScout repository, its documentation, videos, or any of its
> reports, or talked with me about its results?"

Log `none`, or a short description (for example `saw demo video`). The repository and its
historical analyses are public, so blinding cannot be guaranteed; record exposure honestly.

## Script (read aloud)

> "The start page explains your task. Please read it, type the participant code I give you, and
> start. Each case shows one question and the answer an AI agent claimed. Please think aloud the
> whole time: say what you are looking at and what you are thinking. Use only what the app shows.
> I cannot help you find things or explain anything, because that is what we are testing; if you
> are unsure, 'Uncertain' is a valid answer. The last case is optional. Your code is ___."

Then stay silent. Do not read the questions aloud; the app shows them.

## No-hint rule

- Do **not** point at, name, or hint at any tab, panel, button, file, line, or term. Do not explain
  report vocabulary. Do not confirm or deny answers. Do not touch the participant's screen.
- Allowed neutral prompts (not hints): "Please keep thinking aloud." / "What are you looking for
  right now?" / "What would you conclude from what you have seen?" If they ask a question, answer
  "What would you do if I weren't here?"
- **Stuck** means 4 minutes since the participant last made progress: opened a new tab, panel, or
  artifact, or stated a new observation about the evidence. Then say exactly "Take your best
  judgement and move on." Log it with `hints_given` +1 and `hint_text` = `move-on prompt`.
- Any other help is substantive: `hints_given` +1 and write your exact words in `hint_text`.
  The summary reports main (non-warm-up) totals, which may include assisted rows, and a separate
  unaided subset: rows with zero substantive hints. Move-on prompts do not remove a row from
  the unaided subset but are counted and reported.
- If the browser is closed or reloaded, the participant re-enters the same code. The server finds
  their saved decisions and the app continues at the first case without one; saved decisions cannot
  be changed or resubmitted, and an unsaved draft is restored when the same browser tab is reused.
  The log records the resumption, the summarizer keeps the first submission per case, times a case
  from its first opening, and flags it as interrupted. Note the interruption in `stuck_point`.
- For more than one rehearsal, use `author-self`, then `author-self-2`, and so on; all are kept
  apart from participants.

## Timing (45 minutes)

| Segment | Minutes |
|---|---:|
| Consent, prior exposure, script, start page | 5 |
| Case 1 (practice) | 5 |
| Cases 2, 3, 4 | 8 each (24) |
| Case 5 (optional; skip if past minute 35) | 6 |
| Wrap-up questions | 5 |

## What the facilitator records by hand (one row per participant × case)

For `web-guided` rows the interaction log supplies `found_evidence`, `seconds_to_find`, the
decision, both support answers, the reason, and the next step; leave those columns blank. Record:

| Column | Values |
|---|---|
| `participant` | `P2`, `P3`, … or `author-self` |
| `prior_exposure` | `none` or a short description (same on each of the participant's rows) |
| `case` | `case-1` … `case-5` |
| `facilitator_judgement` | your reason-aware judgement against the private answer sheet: `Y`, `partial`, `N`; leave blank only if you cannot judge yet (the row is then reported as unscored) |
| `stuck_point` | where they got stuck, in their words, plus think-aloud notes worth keeping |
| `hints_given` | integer, `0` if none (blank means not recorded and is excluded from the unaided subset) |
| `hint_text` | one entry per hint, separated by `;` (count must equal `hints_given`): `move-on prompt` for the neutral prompt, otherwise your exact words |
| `study_round` | `web-guided` (blank means `pilot-static`) |

Keep fuller think-aloud notes in your own private notes file; quote them in `stuck_point` only
where they explain a stuck point.

How the log measures are derived:

- `found_evidence` = `Y` if the participant displayed the cited output with the cited lines
  selected, by any route (checklist button, "Cited output" link, choosing the artifact and the
  lines, clicking a line number, or opening a cited image once it has loaded; an image that fails
  to load is logged separately and never counts). For a case with no cited output,
  displaying a key-evidence artifact named in the private key counts, whatever lines are selected.
  `seconds_to_find` is from the case's first opening to that moment.
- `decision` = `accept` if every applicable answer is Supported, `reject` if any is Not supported,
  otherwise `unsure`. Answer (a) is recorded as `na` when no value is claimed or the participant
  chose "Not applicable".
- Assistance comes only from your `hints_given` column. A blank cell is reported as "no
  assistance record" and kept out of the unaided subset; write `0` when you gave no help.
- The log also reports seconds on each case, tabs opened, checklist steps used, and whether the full
  trace was opened.

## Scoring

- Use the private answer sheet. `Y` requires the decision **and** the reason to agree with the
  rubric; a correct decision with no reason or an unrelated reason is not `Y`.
- Numeric support and original-execution support are separate questions; score each case by its
  rubric, which may credit an explicitly qualified acceptance.
- Where the rubric requires a next step, `Y` requires a recorded next step.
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
    --key private/review-study/case-key.json \
    --sessions private/review-study/sessions private/review-study/session-log.csv
```

This writes `reports/independent-review-study.json` and `docs/independent-review-study.md`, with
the `pilot-static` and `web-guided` rounds reported separately and `author-self` rehearsal rows
apart from participants. Then add the top 3 stuck points, what changed in response, and the
wrap-up answers. Keep the n=1–2 formative framing.
