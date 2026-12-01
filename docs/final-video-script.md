# Final presentation video: script fitted to the instructor template (v2)

**Status: script approved in wording by the author; restructured into the instructor template's
seven sections. No audio has been generated. Screen recordings still to capture (see the end).**

- Due before class on 2026-12-03. The instructors asked for about 3.5 minutes, focused on the
  problem, the technology, the code, a working demonstration and the important risks or
  limitations; clarity and substance over production quality.
- Template: `deliverable3-template.pptx` (Introduction 10 s, Pitch 30 s, Technology 30 s,
  Code 1 min, Demo 1 min, Risk 30 s; about 3:40).
- Deck: [`deliverables/final-video/reproscout-final.pptx`](../deliverables/final-video/reproscout-final.pptx);
  every slide's speaker notes hold that slide's narration. Previews are in
  `deliverables/final-video/preview/`.
- Terms: "participants" are the two people in the review study; "people" or "users" are product
  users. Never use participant names.
- Narration is first person plural where the draft had it ("our runs"); read at about 135 words
  per minute.

## Timing summary (135 wpm)

| # | Template section | Template time | Words | Est. time at 135 wpm | Timecode |
|---|---|---:|---:|---:|---|
| 1 | Introduction | 0:10 | 24 | 0:11 | 0:00–0:11 |
| 2 | Pitch | 0:30 | 71 | 0:32 | 0:11–0:42 |
| 3 | Technology | 0:30 | 68 | 0:30 | 0:42–1:13 |
| 4 | Code | 1:00 | 116 | 0:52 | 1:13–2:04 |
| 5 | Demo | 1:00 | 139 | 1:02 | 2:04–3:06 |
| 6 | Results and risk | 0:30 | 140 | 1:02 | 3:06–4:08 |
| | **Total** | **3:40** | **558** | **≈ 4:08** | |

Word counts cover the narration only (the `>` lines, without source comments), split on
whitespace, so numbers and "GPT-5.4" count as one word each. Times exclude pauses.

**Over budget by about 28 s against the template, mostly in sections 5 and 6**, because the user-approved
results wording (the scorer framing and the participants' reason) and the closing line are kept
verbatim. The 41/41 sentence has already moved into the Demo section. If the recorded audio runs
past 4:00, cut in this order (each cut is a whole sentence, so the rest still reads):

1. Code: "Together, these turn 'trust me' into 'check for yourself.'" (−9 words, ≈ 4 s)
2. Technology: "And GitHub Actions tests every change." (−6 words, ≈ 3 s)
3. Results: "The scorer alone would have passed both." (−7 words, ≈ 3 s)
4. Demo: the clause ", saved by the controller, so the agent can't edit it" (−10 words, ≈ 4 s)

Cuts 1–4 together bring the total to 526 words, ≈ 3:54. Do not cut the closing line: it
carries the agreed limitation ("works on prepared projects").

---

## 1. Introduction (0:00–0:11) — template "10 seconds – Introduction"

**Narration**

> Hi, I'm Weibing Wang, and this is ReproScout. It makes an AI agent's claim that it reproduced a paper's result something you can check.

**On screen** — Slide 1 (title): "ReproScout — making AI reproduction claims checkable",
"Weibing Wang · MIT 1.125 · Final".

<!-- Source: README.md first paragraph (individual MIT 1.125 project by Weibing Wang). -->

---

## 2. Pitch (0:11–0:42) — template "30 seconds – Pitch"

**Narration**

> More and more people ask AI agents to rerun a paper's code and check its results. But an agent usually hands back one line: "Reproduced. The answer is 0.83." <!-- illustrative; 0.83 is the rounded value (0.8259) the agent reported in study case-2, the modified-code run (private case key; docs/independent-review-study.md case table, case-2) -->
> In our runs, agents quietly changed the author's code, cited the wrong statistic, and still got marked correct. <!-- docs/independent-review-study.md "Cases": case-2 "Author code modified before the answer was produced", case-4 "Scored correct, but the cited evidence does not show the requested statistic"; the scorer had also marked case-2 correct (see "Scorer status of the two trap cases" in that doc) -->
> ReproScout makes those claims checkable: every answer links to the exact output behind it, and the report shows whether the author's code was changed. <!-- README.md "Demonstrated contribution and scope" (links from candidate answers to original execution output; input and source-integrity checks) -->

**On screen** — Slide 2: three cards "Changed the author's code" / "Cited the wrong statistic" /
"Marked correct anyway", then the one-line value proposition.

---

## 3. Technology (0:42–1:13) — template "30 seconds – Technology"

**Narration**

> Each project runs in an offline Docker sandbox, from an image pinned by its digest. <!-- README.md "What works": archived author images pinned by digest; no runtime network -->
> The agent is built on Inspect AI, using GPT-5.4 mini through MIT's Parley gateway. <!-- README.md (Inspect AI as infrastructure; gpt-5.4-mini-2026-03-17); docs/parley-provider.md -->
> The controller hashes the author's files before and after every run, and every model call has a hard budget. <!-- src/reproscout/controlled.py:143-151 verify() before each execution; src/reproscout/validation.py:78-98 source_audit() at sandbox cleanup; README.md "Budget and pricing" (per-request cost reservation, token cap, at most 20 calls per sample) -->
> People review results in a React web app, or open a portable report offline. And GitHub Actions tests every change. <!-- frontend/src/main.tsx (React); README.md "What works" (portable HTML reports); .github/workflows/checks.yml (on push and pull_request: pytest, ruff, frontend check) -->

**On screen** — Slide 3: architecture diagram drawn with shapes: Prepared project → Offline Docker
sandbox ↔ Inspect agent → Controller evidence snapshots + hash audit → Scorer / review → Web app +
offline report; footer chips "GPT-5.4 mini via MIT Parley · per-call budget · CI on every change".

---

## 4. Code (1:13–2:04) — template "1 minute – Code"

**Narration**

> Three pieces of code do most of the work.
>
> First, the agent can't run code it wrote itself. Its only execution tool takes the path of an original author file. If that file isn't in the inventory, or its hash no longer matches, execution is refused. <!-- src/reproscout/controlled.py:1 module docstring ("model-selected original files, never model-written code"); :54-57 author_command() "Only inventoried original author files can execute"; :143-151 verify() "Original input changed or missing; execution refused"; :184-197 execute_author() calls both -->
>
> Second, every answer must cite output from a successful run. An output counts only if the author's script exits cleanly. If a citation points anywhere else, the submission is refused. <!-- src/reproscout/controlled.py:228-232 (verified_execution = exit code 0); :104-111 validate_provenance(); src/reproscout/agent.py:255-268 submit_report() records status "refused" and raises ToolError -->
>
> Third, the source audit. When the sandbox shuts down, it re-hashes every input file and records which ones changed, so any change to the author's code shows up in the report. <!-- src/reproscout/validation.py:78-98 source_audit(): sha256sum of the inventory, writes source-audit.json with checked_files, unchanged, changed_or_missing -->
>
> Together, these turn "trust me" into "check for yourself."

**On screen**

- Slide 4 (code 1/3), during "First…": `src/reproscout/controlled.py:54-57` and `:143-151`;
  highlighted: the inventory check and the hash comparison with "execution refused".
- Slide 5 (code 2/3), during "Second…": `controlled.py:228-231` (exit code 0 → `verified_execution`)
  and `controlled.py:104-111` `validate_provenance`; highlighted: the `raise ValueError(...)`.
- Slide 6 (code 3/3), during "Third…": `src/reproscout/validation.py:82-95` `source_audit`;
  highlighted: the `changed = [...]` comparison and `"unchanged"`.
- Optional (2 s): `agent.py:255-268`, the `status="refused"` record, if there is room.

Snippets on the slides are copied from the source at `ea7cbf5`; only line wrapping and `…`
elisions differ, and each caption gives the file and line range.

---

## 5. Demo (2:04–3:06) — template "1 minute – Demo"

**Narration**

> Here's a real run on a scikit-learn regression example. Asked for the test mean squared error, the agent answers 2548.07 and cites line 3 of the output. <!-- reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/completed/…-sklearn-diabetes-ols-102-run-A1/artifacts/step-003.stdout.txt line 3 "Mean squared error: 2548.07"; docs/intended-host-acceptance.md "Completed run" row -->
> One click opens that exact line, saved by the controller, so the agent can't edit it. <!-- README.md "What works": controller-owned evidence snapshots; the report links to artifacts/step-003.stdout.txt.html#L3 -->
> The source audit shows all four input files unchanged, and the whole report exports as a folder that opens offline. <!-- COMPLETED/source-audit.json: checked_files 4, unchanged true; docs/intended-host-acceptance.md gates "offline export" -->
>
> Now a run that gets stuck: the script needs a data file that isn't in the release. ReproScout keeps the partial output, points to the exact error line, and suggests the next step: supply the data and rerun the original code. <!-- BLOCKED/blocker.json: kind offline_dependency, evidence step-003.stderr.txt line_start 43, next_action "Provide the exact author-required data or dependency in a newly prepared input; retain this attempt."; synthetic acceptance fixture (docs/intended-host-acceptance.md "The two examples") -->
>
> On a fresh install inside MIT's network, this whole path passed all 41 end-to-end checks, including the blocked run. <!-- reports/intended-host-acceptance-v11.json: status passed, 41 gates all true; docs/intended-host-acceptance.md Mac mini table. Non-target host (macOS arm64, emulated amd64 containers), one attempt, fresh clone with warm uv cache -->
>
> Last, the guided review mode: the same checklist on every case, and the automatic score hidden. <!-- docs/independent-review-study.md "Guidance comes from the product" and "Scorer correctness hidden"; src/reproscout/study.py -->

**On screen**

1. Slide 7 marker, then **[screen recording: diabetes run]**: open COMPLETED `report.html` offline
   (unzipped export, `file://` address bar), scroll to Q2, hold on `2548.07`, click the citation
   → `artifacts/step-003.stdout.txt.html#L3` with line 3 highlighted (hold 2–3 s); back to
   "Input and source integrity" (`checked_files: 4`, `unchanged: true`).
2. **[screen recording: blocked run]**: BLOCKED `report.html`; outcome "blocked"; partial stdout;
   follow the blocker citation to `step-003.stderr.txt.html#L43`; show the next action.
   Caption: "Synthetic acceptance fixture; the blocker is intentional."
3. During the 41-checks sentence: Slide 8 (41/41 card) or `reports/intended-host-acceptance-v11.json` with
   `"status": "passed"` and the gates. Caption: "One attempt, MIT network, Mac mini — not the
   documented Linux target."
4. **[screen recording: guided review mode]** (≈ 5 s): study-mode start page and a case page
   with the checklist and status strip (`reproscout serve --study`, participant code
   `recording`, do not submit; command in "Recordings to capture").
5. Fallback stills if a recording is not ready: Slide 7 shows
   `deliverables/new-project-export-v9.png` (retained stdout of the diabetes example, cropped)
   and `deliverables/workspace-review-v8.png` (evidence inspector in the web app, a different
   project); both are labelled on the slide. Slide 8 carries the blocked-run facts
   (`blocker.json`), the 41/41 card and the guided-review card.

---

## 6. Results and risk (3:06–4:08) — template "30 seconds – Risk"

**Narration**

> The controls work. In our strictest runs, ReproScout refused four answers that couldn't be traced to a successful run of the author's code. <!-- audits/aris/RESULT_TO_CLAIM.md R2 "Supported": "4 non-null submissions were refused for lacking provenance" (v6 condition B, controlled execution) -->
>
> Two participants then tried the guided review mode. The automatic scorer had marked two of the cases correct. But one answer came from code the AI had quietly changed, and the other cited a regression coefficient as a median. The scorer alone would have passed both. With ReproScout, both participants caught both. <!-- docs/independent-review-study.md "Web-guided results" (case-2 and case-4: Y for both W1 and W2) and "Scorer status of the two trap cases"; reports/independent-review-study.json rounds.web-guided per_case and repeat_participants. W1 is a repeat of pilot participant P1; W2 is the only first-exposure reviewer (see Q&A) -->
>
> They told us why: they could open the exact output, follow the trace, and see whether the agent had changed anything, instead of taking on faith a result from code that might have been changed. <!-- docs/independent-review-study.md "Wrap-up feedback relayed by the facilitator" (facilitator-relayed paraphrase, not verbatim) -->
>
> Today ReproScout works on prepared projects, and it's open source: you can browse real reports on our public website, or install the app and run it yourself. Thanks for watching. <!-- README.md "Demonstrated contribution and scope" (prepared scientific projects), LICENSE, public website https://wuhubing.github.io/reproscout/ (read-only), README install instructions; running a new execution needs a reachable model provider (see Q&A 6) -->

**On screen**

- Slide 9: three large-number cards: **4** answers refused (no trace to a successful original
  run) · **41/41** end-to-end checks (fresh install, MIT network) · **2 of 2** participants caught
  both traps the scorer passed. Small caption under the cards: "v6 controlled runs ·
  one attempt, non-target host · formative study, author-scored, one participant was a repeat".
- Slide 10: the participants' reason in third person, marked "Paraphrase relayed by the facilitator
  after the sessions; not a verbatim quote"; a "Limit: works today on prepared projects" box; then
  "Open source", `https://wuhubing.github.io/reproscout/` and `https://github.com/Wuhubing/reproscout`.

---

## Claims the video must not make

- A public hosted execution service, or a promise of one (the website is a read-only archive).
- A larger study, or any speed, accuracy or usability benefit for researchers.
- That the full pass ran on the documented amd64 Linux target, or that one attempt measures reliability.
- That the two participants were both first-time reviewers (W1 repeated the pilot).
- That the participants' reason is a verbatim quote.
- General reproduction of arbitrary papers; any lesson effect.

---

## Likely Q&A

**1. Did the end-to-end acceptance pass on the documented target?**
No. On a fresh GitHub-hosted Ubuntu runner, the locked install, `doctor`, all 163 tests and the
image pull passed, then the first model call failed: MIT Parley is reachable only inside MIT. The
41/41 pass ran once on a Mac mini inside the MIT network, with the Linux containers emulated, so it
is not the documented target and one attempt is not a reliability measurement.
<!-- docs/intended-host-acceptance.md "Recorded runner result"; reports/intended-host-acceptance-v11.json scope.host -->

**2. Were both participants first-time reviewers?**
No. One had taken a static-pack pilot of the same five cases a few hours earlier and then repeated
them in the guided mode, so their result is a repeat, confounded by learning. The headline
first-exposure result is one person (W2), who caught both traps with no hints. The repeat
participant also caught both.
<!-- docs/independent-review-study.md "Participant ids", "Limitations" (Repeat participant) -->

**3. Who scored the study?**
I did, against a rubric written before the sessions; I also wrote the cases and facilitated the
web round. There was no blind second scorer. "Caught" means the reason pointed at the changed
author file (case-2) or the coefficient-versus-median mismatch (case-4), scored Y.
<!-- docs/independent-review-study.md "Scoring", "Limitations" (Not blind) -->

**4. Two people is tiny. What does it show?**
That the guided mode made the two traps findable without hints for these two people, compared with
a static-pack pilot that caught neither. It is formative: no usability claim, no comparison with an
ordinary review workflow, and blocked-run next steps and figure reasoning stayed weak (both
partial).
<!-- docs/independent-review-study.md "Summary", per-case tables (case-3, case-5 partial) -->

**5. What were the four refused answers, and does "verified" mean correct?**
In the v6 controlled runs, four non-null submissions cited output that was not from a successful
original execution, and the tool refused them. Passing that check shows execution restrictions and
output lineage, not semantic correctness; whether the number answers the question is still the
reviewer's job, which is exactly what the case-4 trap tests.
<!-- audits/aris/RESULT_TO_CLAIM.md R2 "Supported" and "Not supported" -->

**6. Can someone outside MIT run it?**
They can install it, run the tests and browse the reports and the public website. A new execution
needs a model provider: the recorded runs used MIT Parley, which only works inside MIT; the model
calls go through Inspect's OpenAI provider, so another OpenAI-compatible endpoint can be set with
`OPENAI_BASE_URL`, but the acceptance pass has only been recorded with Parley.
<!-- docs/parley-provider.md; README.md "Budget and pricing" -->

**7. What is synthetic in the demo?**
The blocked project is a fixture written for acceptance testing; its missing file is intentional.
The acceptance reviews were scripted and are labelled `automated`. The diabetes example is the
unchanged scikit-learn example, and its numbers come from a real run.
<!-- docs/intended-host-acceptance.md "The two examples", "Reviews are automated, not human" -->

**8. Did the participants really say that?**
It is a paraphrase the facilitator relayed after the sessions, not a recorded quote. One
participant's wrap-up had first been noted as not recorded; the facilitator later reported that
both gave this reason.
<!-- docs/independent-review-study.md "Wrap-up feedback relayed by the facilitator" -->

---

## Pronunciation list (TTS)

| Written | Say |
|---|---|
| ReproScout | "REP-roh-scout" (rhymes with "repo scout") |
| Inspect AI | "in-SPECT A-I" (letters A, I) |
| SHA / SHA-256 | "shah" / "shah two-fifty-six" (not spoken in the current narration) |
| Parley | "PAR-lee" |
| scikit-learn | "SY-kit learn" |
| 2548.07 | "twenty-five forty-eight point zero seven" |
| GPT-5.4 mini | "G-P-T five point four mini" |
| 0.83 | "zero point eight three" |
| 41 | "forty-one" |
| MIT 1.125 | "M-I-T one point one two five" (title slide only, not spoken) |

---

## Slide list

| # | Template section | Slide | Narration in notes |
|---|---|---|---|
| 1 | Introduction | Title: ReproScout — making AI reproduction claims checkable | §1 |
| 2 | Pitch | Three "what went wrong" cards + value proposition | §2 |
| 3 | Technology | Architecture diagram (shapes) + CI line | §3 |
| 4 | Code 1/3 | `controlled.py:54-57`, `:143-151` — only hash-verified author files run | §4 ¶1–2 |
| 5 | Code 2/3 | `controlled.py:228-232`, `:104-111` — answers must cite a successful run | §4 ¶3 |
| 6 | Code 3/3 | `validation.py:82-95` — the source audit, with the diabetes run's result | §4 ¶4–5 |
| 7 | Demo | [screen recording: diabetes run] + two labelled stills | §5 ¶1 |
| 8 | Demo | [screen recording: blocked run] / [guided review mode] + blocker facts + 41/41 | §5 ¶2–4 |
| 9 | Risk / results | Number cards: 4 refused · 41/41 · 2 of 2, with scope captions | §6 ¶1–2 |
| 10 | Risk / close | Participants' reason (paraphrase), limit, URLs | §6 ¶3–4 |

The deck is generated by `deliverables/final-video/build_deck.py` from the instructor template
(python-pptx; see its docstring). Snippet text was checked against the source; the only
difference is the wrapped `ValueError` message on slide 5, which the caption marks "(lines
wrapped)".

## Recordings to capture (manual)

1. **[screen recording: diabetes run]** — COMPLETED export opened offline (see section 5, item 1).
   Path: `reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/completed/20261130T013746608947Z-sklearn-diabetes-ols-102-run-A1/report.html`.
2. **[screen recording: blocked run]** — BLOCKED export:
   `reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/blocked/20261130T013805404581Z-diabetes-external-validation-blocked-run-A1/report.html`.
3. **[screen recording: guided review mode]** — on the facilitator host with the private files:

   ```bash
   uv run python scripts/build_review_study_workspace.py \
       --spec private/review-study/case-spec.json --out private/review-study/workspace
   uv run reproscout serve --study private/review-study/workspace \
       --study-log private/review-study/recording-sessions --port 8765
   ```

   Open `http://127.0.0.1:8765`, enter participant code `recording`, and submit nothing.
4. Narration audio (own voice or the authorized cloned voice; if cloned, disclose it in the
   video description).
5. Optional code walk: scroll `src/reproscout/controlled.py` in an editor during section 4 in place
   of, or after, the code slides.
