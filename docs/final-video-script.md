Published video: https://youtu.be/3fkJ3YcN-SU (3:47, narration by an authorized AI clone of the author's voice).

# Final presentation video: script fitted to the instructor template (final cut v4, 3:47)

**Status: wording approved by the author; v3 applies the author-approved cuts (see "Cuts applied in
v3"), and the final cut v3 and v4 changes approved by the author (see "Final cut v3 changes" and
"Final cut v4 changes").
Narration is produced with the author's enrolled cloned voice, and the demo uses genuine
screen captures (production notes are in `private/final-video-v2/`, which is not committed).**

- Due before class on 2026-12-03. The instructors asked for about 3.5 minutes, focused on the
  problem, the technology, the code, a working demonstration and the important risks or
  limitations; clarity and substance over production quality.
- Template: `deliverable3-template.pptx` (Introduction 10 s, Pitch 30 s, Technology 30 s,
  Code 1 min, Demo 1 min, Risk 30 s; about 3:40).
- Deck: [`deliverables/final-video/reproscout-final.pptx`](../deliverables/final-video/reproscout-final.pptx);
  every slide's speaker notes hold that slide's narration. Previews are in
  `deliverables/final-video/preview/`.
- Slide titles are plain, without the template's timing labels ("ReproScout", "The problem",
  "How it's built", "Code · …", "Demo · …", "Results", "What ReproScout delivers"). Slides 1 and 10 use a drawn
  navy gradient with a faint grid and code-line motif instead of the template's stock photo.
- Terms: "participants" are the two people in the review study; "people" or "users" are product
  users. Never use participant names.
- Narration is first person plural where the draft had it ("our runs"); read at about 135 words
  per minute.

## Timing summary (135 wpm)

| # | Template section | Template time | Words | Est. time at 135 wpm | Timecode |
|---|---|---:|---:|---:|---|
| 1 | Introduction | 0:10 | 24 | 0:11 | 0:00–0:11 |
| 2 | Pitch | 0:30 | 52 | 0:23 | 0:11–0:34 |
| 3 | Technology | 0:30 | 60 | 0:27 | 0:34–1:01 |
| 4 | Code | 1:00 | 86 | 0:38 | 1:01–1:39 |
| 5 | Demo | 1:00 | 144 | 1:04 | 1:39–2:43 |
| 6 | Results and close | 0:30 | 167 | 1:14 | 2:43–3:57 |
| | **Total** | **3:40** | **533** | **≈ 3:57** | |

The final cut v4 video runs 3:46.9 (226.9 s). The cloned voice reads at about 120 wpm and the
spelled-out numbers in Results are long when spoken, so long pauses were shortened and the whole
narration plays 8% faster with its pitch unchanged (atempo 1.08, approved for v4 after v3's 1.04;
ASR found no new word errors at 1.08); see "Production (v3)" at the end.

Word counts cover the narration only (the `>` lines, without source comments), split on
whitespace, so numbers and "GPT-5.4" count as one word each. Times exclude pauses.

**Cuts applied in v3 (approved by the author), from 558 words to 506:**

1. Technology: dropped "And GitHub Actions tests every change." (the CI line stays on slide 3).
2. Code: one sentence trimmed from each beat: "Its only execution tool takes the path of an
   original author file." (merged into "If the file it names…"); "An output counts only if the
   author's script exits cleanly." and "If a citation points anywhere else, the submission is
   refused." (merged into "…a successful run of the author's script. Otherwise, the submission is
   refused."); and "Together, these turn 'trust me' into 'check for yourself.'"
3. Demo: dropped "Last, the guided review mode: the same checklist on every case, and the
   automatic score hidden." Results already introduces the guided review mode; the guided-mode
   screen capture now plays under that Results sentence.
4. Results: 41/41 is said once, in Demo; slide 9's 41/41 card is replaced by "2 trap cases the
   automatic scorer had marked correct".

**Final cut v3 changes (approved by the author):**

1. Results (slide 9): four cards (368 runs · 4,448 evidence files · 20 CORE-Bench capsules ·
   2 of 2 participants) replace the three cards; the narration opens with the run and evidence
   counts.
2. Ending (slide 10): a strengths recap ("What ReproScout delivers", three lines with check icons,
   the limit in a small line, the two links) replaces "Why it helped"; the participants'
   reason is now the recap sentence "That's why participants caught problems the automatic
   scorer missed."
3. The yellow "Screen capture: …" placeholder banners on slides 7 and 8 are gone; the visuals
   were enlarged into the space.

**Final cut v4 changes (approved by the author):**

1. Technology: the first two sentences now say where things run: the author's code in the
   offline sandbox, the model outside it, acting only through controlled tools. Slide 3 labels
   the agent and model box "outside the sandbox" and the arrow "controlled tools".
2. Demo: the 41-checks sentence now explains what the automated second-machine run covered;
   the slide 8 footnote (Mac mini, not the documented Linux target) is unchanged.
3. Results: the participants' reason ("They told us why: …") follows "both participants caught
   both."
4. Pitch: ends at "ReproScout makes those claims checkable." (the clause after it is dropped).

Trims applied for length (from the approved list, in its order of preference, as few as needed):
only the ending's "That's why participants caught problems the automatic scorer missed." was
dropped (Results already gives the reason). The other listed trims (Technology "each model call
is budgeted", Demo 1 "saved by the controller,", Introduction "It makes AI reproduction claims
checkable.") were not needed once the narration played at 1.08.

If the recorded audio still runs long, the next cut is Results: "The scorer alone would have
passed both." (−7 words, ≈ 3 s). Do not cut the closing line: it carries the agreed limitation
("needs a prepared project; it doesn't yet start from just a paper").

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
> ReproScout makes those claims checkable. <!-- README.md "Demonstrated contribution and scope" (links from candidate answers to original execution output; input and source-integrity checks). Cut in v4: ": every answer links to the exact output behind it, and the report shows whether the author's code was changed." (still on slide 2 as the value proposition) -->

**On screen** — Slide 2: three cards "Changed the author's code" / "Cited the wrong statistic" /
"Marked correct anyway", then the one-line value proposition.

---

## 3. Technology (0:42–1:10) — template "30 seconds – Technology"

**Narration**

> The author's code runs in an offline Docker sandbox. <!-- README.md "What works": archived author images pinned by digest; no runtime network -->
> The model runs outside it, through MIT's Parley gateway, and can act only through a few controlled tools. <!-- README.md:36 "Inspect ReAct with project-owned shell, file, image/PDF, and evidence submission tools"; model calls go from the host through Inspect's OpenAI provider to MIT Parley (docs/parley-provider.md; gpt-5.4-mini-2026-03-17), not from inside the sandbox; src/reproscout/controlled.py execute_author() is the only execution path into the sandbox. Replaced in v4: "Each project runs in an offline Docker sandbox, from an image pinned by its digest. The agent is built on Inspect AI, using GPT-5.4 mini through MIT's Parley gateway." (Inspect AI and GPT-5.4 mini stay on slide 3) -->
> The controller hashes the author's files before and after every run, and every model call has a hard budget. <!-- src/reproscout/controlled.py:143-151 verify() before each execution; src/reproscout/validation.py:78-98 source_audit() at sandbox cleanup; README.md "Budget and pricing" (per-request cost reservation, token cap, at most 20 calls per sample) -->
> People review results in a React web app, or open a portable report offline. <!-- frontend/src/main.tsx (React); README.md "What works" (portable HTML reports). Cut in v3: "And GitHub Actions tests every change." (.github/workflows/checks.yml: on push and pull_request, pytest, ruff, frontend check; still shown on slide 3) -->

**On screen** — Slide 3: architecture diagram drawn with shapes: Prepared project → Offline Docker
sandbox ("author code runs here") ↔ "controlled tools" ↔ Agent + model ("outside the sandbox ·
Inspect AI, GPT-5.4 mini via MIT Parley") → Controller evidence snapshots + hash audit → Scorer / review → Web app +
offline report; footer chips "GPT-5.4 mini via MIT Parley · per-call budget · CI on every change".

---

## 4. Code (1:10–1:48) — template "1 minute – Code"

**Narration**

> Three pieces of code do most of the work.
>
> First, the agent can't run code it wrote itself. If the file it names isn't in the inventory, or its hash no longer matches, execution is refused. <!-- src/reproscout/controlled.py:1 module docstring ("model-selected original files, never model-written code"); :54-57 author_command() "Only inventoried original author files can execute"; :143-151 verify() "Original input changed or missing; execution refused"; :184-197 execute_author() calls both -->
>
> Second, every answer must cite output from a successful run of the author's script. Otherwise, the submission is refused. <!-- src/reproscout/controlled.py:228-232 (verified_execution = exit code 0); :104-111 validate_provenance(); src/reproscout/agent.py:255-268 submit_report() records status "refused" and raises ToolError -->
>
> Third, the source audit. When the sandbox shuts down, it re-hashes every input file and records which ones changed, so any change to the author's code shows up in the report. <!-- src/reproscout/validation.py:78-98 source_audit(): sha256sum of the inventory, writes source-audit.json with checked_files, unchanged, changed_or_missing -->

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

## 5. Demo (1:48–2:43) — template "1 minute – Demo"

**Narration**

> Here's a real run on a scikit-learn regression example. Asked for the test mean squared error, the agent answers 2548.07 and cites line 3 of the output. <!-- reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/completed/…-sklearn-diabetes-ols-102-run-A1/artifacts/step-003.stdout.txt line 3 "Mean squared error: 2548.07"; docs/intended-host-acceptance.md "Completed run" row -->
> One click opens that exact line, saved by the controller, so the agent can't edit it. <!-- README.md "What works": controller-owned evidence snapshots; the report links to artifacts/step-003.stdout.txt.html#L3 -->
> The source audit shows all four input files unchanged, and the whole report exports as a folder that opens offline. <!-- COMPLETED/source-audit.json: checked_files 4, unchanged true; docs/intended-host-acceptance.md gates "offline export" -->
>
> Now a run that gets stuck: the script needs a data file that isn't in the release. ReproScout keeps the partial output, points to the exact error line, and suggests the next step: supply the data and rerun the original code. <!-- BLOCKED/blocker.json: kind offline_dependency, evidence step-003.stderr.txt line_start 43, next_action "Provide the exact author-required data or dependency in a newly prepared input; retain this attempt."; synthetic acceptance fixture (docs/intended-host-acceptance.md "The two examples") -->
>
> To show it works beyond my laptop, I installed it from scratch on a second machine and ran the whole workflow automatically: install, both runs, evidence links, export, and a server restart. All 41 checks passed, including this blocked run. <!-- reports/intended-host-acceptance-v11.json: status passed, 41 gates all true (install_succeeded, doctor, tests_passed, completed_* and blocked_* runs, *_report_links_resolve and *_citations_open, *_export_*, restart_persistence); docs/intended-host-acceptance.md Mac mini table. Second machine = a Mac mini inside the MIT network, fresh clone with warm uv cache, emulated amd64 containers, one attempt; not the documented Linux target (slide 8 footnote). Replaced in v4: "On a fresh install inside MIT's network, this whole path passed all 41 end-to-end checks, including the blocked run." -->
<!-- Cut in v3: "Last, the guided review mode: the same checklist on every case, and the automatic score hidden." (docs/independent-review-study.md "Guidance comes from the product" and "Scorer correctness hidden"; src/reproscout/study.py). The guided-mode capture plays under the Results sentence that introduces the mode. -->

**On screen**

Recorded as genuine screen captures (headless Chromium, 1920×1080; see "Production (v3)"),
cut to the narration by the ASR word timings:

1. Slide 7 (both images are crops of the captures of this same run), then the completed run in
   the web app: Q2 clicked on "answers 2548.07", the evidence inspector opens
   `step-003.stdout.txt` at line 3; line 3 outlined on "One click opens that exact line"; the
   "Source integrity" tab ("Original inputs unchanged · 4 files checked") on "four input files
   unchanged". On "the whole report exports…": the exported `report.html` opened offline
   (`file://`), the Q2 row, and its citation clicked → `step-003.stdout.txt.html#L3`.
2. The blocked run in the web app: "Blocked" and the "Known offline dependency blocker" callout
   outlined on "gets stuck"; the partial stdout (lines 1–5, the "not found; downloading" line
   outlined) on "keeps the partial output"; the blocked export opened offline with its citation
   clicked → `step-003.stderr.txt.html#L43` on "the exact error line" (in the web app the evidence
   panel is taller than the window, so line 43 cannot be scrolled into view there); back in the
   app, the callout's next action outlined on "suggests the next step".
3. During the second-machine sentences: Slide 8 (41/41 card, footnote "one attempt on a Mac mini, not
   the documented Linux target").
4. Guided review mode (≈ 7 s, under the Results sentences "Two participants then tried the guided
   review mode. The automatic scorer had marked two of the cases correct."): the study start page
   and its checklist, then case 1 (the practice case, no trap) with the status strip outlined.
   Participant code `demo-capture`, nothing submitted, logs in a separate directory.

---

## 6. Results and close (2:43–3:47) — template "30 seconds – Risk"

**Narration**

> Across 368 runs on twenty published research projects from the CORE-Bench benchmark, every run kept its evidence: 4,448 files, each hash-checked. <!-- reports/run-index.json: 368 records, 20 distinct task_id values; split counts 309 official_test runs (15 capsules) and 59 official_train runs (5 capsules) of CORE-Bench. audits/aris/EXPERIMENT_AUDIT.md: "4,448 artifact hashes match the files" (all indexed artifact hashes re-verified). Each run has a portable evidence report (README.md "What works") -->
> In the strictest runs, ReproScout refused four answers it couldn't trace. <!-- audits/aris/RESULT_TO_CLAIM.md R2 "Supported": "4 non-null submissions were refused for lacking provenance" (v6 condition B, controlled execution) -->
>
> Then two participants tried the guided review mode. The automatic scorer had marked two of the cases correct. But one answer came from code the AI had quietly changed, and the other cited a regression coefficient as a median. The scorer alone would have passed both. With ReproScout, both participants caught both. <!-- docs/independent-review-study.md "Web-guided results" (case-2 and case-4: Y for both W1 and W2) and "Scorer status of the two trap cases"; reports/independent-review-study.json rounds.web-guided per_case and repeat_participants. W1 is a repeat of pilot participant P1; W2 is the only first-exposure reviewer (see Q&A) -->
>
> They told us why: they could open the exact output, follow the trace, and see whether the agent had changed anything, instead of trusting a result from code that might have been changed. <!-- docs/independent-review-study.md "Wrap-up feedback relayed by the facilitator" (facilitator-relayed paraphrase, not verbatim; narrated as a summary, never shown in quotation marks). Added back in v4 -->
>
> So here's what ReproScout delivers. Every answer opens the exact output behind it. Every change to the author's code is flagged. And every failure keeps its evidence. <!-- README.md "Demonstrated contribution and scope" (answer-to-output links; source-integrity audit, src/reproscout/validation.py:78-98); blocked runs keep partial output and blocker.json (section 5 demo) -->
<!-- Trimmed in v4 for length: "That's why participants caught problems the automatic scorer missed." (Results now gives the participants' reason) -->
> Today it needs a prepared project, and it's open source: browse real reports on our website, or run it yourself. Thanks for watching. <!-- README.md "Demonstrated contribution and scope" (prepared scientific projects: author code, data, questions and a pinned environment), LICENSE, public website https://wuhubing.github.io/reproscout/ (read-only), README install instructions; running a new execution needs a reachable model provider (see Q&A 6) -->

**On screen**

- Slide 9 ("Results"): four large-number cards: **368** runs, each with a portable evidence
  report · **4,448** evidence files, each hash-recorded and re-verified · **20** published
  research capsules from the CORE-Bench benchmark · **2 of 2** participants caught both traps the
  automatic scorer passed. One-line footnote: "368, 4,448 and 20 cover all retained CORE-Bench
  experiment runs (15 test, 5 training capsules). 2 of 2: small study, scored by the author."
  The guided review mode capture plays under "Then two participants tried the guided review
  mode. The automatic scorer had marked two of the cases correct."
- Slide 10 ("What ReproScout delivers", same navy grid background as slide 1): three large lines
  with check icons ("Every answer opens the exact output behind it", "Every change to the
  author's code is flagged", "Every failure keeps its evidence"), a small line "Limit: needs a
  prepared project (code, data, questions, environment).", then
  `https://wuhubing.github.io/reproscout/` and `https://github.com/Wuhubing/reproscout`.
- No slide text, caption or subtitle uses internal version labels.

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
| 368 | "three hundred sixty-eight" |
| 4,448 | "four thousand four hundred forty-eight" |
| CORE-Bench | "Core Bench" |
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
| 7 | Demo | Same-run crops: cited stdout line 3 + web-app evidence inspector (enlarged) | §5 ¶1 |
| 8 | Demo | Blocker facts + 41/41 + guided review mode cards | §5 ¶2–4 |
| 9 | Results | Number cards: 368 runs · 4,448 files · 20 capsules · 2 of 2, one-line footnote | §6 ¶1–2 |
| 10 | Close | Strengths recap (three check lines), limit, URLs | §6 ¶3 |

The deck is generated by `deliverables/final-video/build_deck.py` from the instructor template
(python-pptx; see its docstring). Snippet text was checked against the source; the only
difference is the wrapped `ValueError` message on slide 5, which the caption marks "(lines
wrapped)".

## Production (v3)

All media live under the gitignored `private/final-video-v2/`; the tools are in `scripts/video/`.

1. **Screen captures** (`scripts/video/capture_demo.py`): Playwright headless Chromium, 1280×720
   CSS viewport with `--force-device-scale-factor=1.5`, so the DevTools screencast frames are
   1920×1080. Real app and real retained runs only: `reproscout serve` (normal mode, loopback) over
   a scratch root holding copies of the two acceptance exports, the exported `report.html` files
   opened via `file://`, and `reproscout serve --study` over a workspace built with
   `scripts/build_review_study_workspace.py` and a separate `--study-log` directory. The only
   additions are a drawn cursor, click ripples and amber outlines.
2. **Narration** (`scripts/video/narrate.py`, input `deliverables/final-video/narration-tts.json`):
   the author's enrolled cloned voice (Qwen TTS, authorized by the author), one request per
   section, spoken forms from the pronunciation list; each take checked with Qwen ASR and
   regenerated when a word was misheard. Long pauses shortened with
   `scripts/video/tighten_pauses.py` (speech untouched). Final cut v3: only Results and the
   ending were regenerated (sections `09-results-v3`, `10-close-v3`; 4 TTS + 4 ASR requests); the
   assembled narration plays at 1.04× with pitch preserved (ffmpeg `atempo`), and every section
   was re-checked with ASR at that speed (`scripts/video/asr_check.py`, 10 requests): 2 single-word
   ASR differences remain, "path"→"pass" in Demo 2 (also present at 1.00× in the v2 audio) and
   "ReproScout"→"ReproScore" in the ending (present in all three takes).
   Final cut v4: Pitch, Technology, Demo 2 and Results regenerated (sections `02-pitch-v4`,
   `03-tech-v4`, `08-demo2-v4`, `09-results-v4`; 7 TTS requests). All three Demo 2 takes had
   "ReproScout keeps" misheard, so its final audio splices the unchanged first part of the v2
   take (0 errors, up to "rerun the original code.") with the new last sentences, cut inside the
   sentence pause; the ending is the v3 take with the trimmed sentence cut out at its pauses
   (no new TTS). Narration plays at 1.08×. ASR at 1.08×: 0 word errors in every section
   except the ending's "ReproScout"→"ReposCore", the same error as at 1.04×. Disclose the cloned voice in the video
   description.
3. **Assembly** (`scripts/video/assemble.py`): slides and captures on a dark stage with the
   subtitles in a band below (never over slide text or UI), cues timed from ASR word timestamps,
   narration normalized to −16 LUFS, 1920×1080 at 30 fps; SRT written alongside.
   `scripts/video/qa_video.py` writes `qa.json` and a contact sheet.

## Recordings to capture (manual, superseded by "Production (v3)")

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
