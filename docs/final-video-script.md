# Final presentation video: script and storyboard (draft)

**Status: draft for the author's review; Scene 6 filled from the finished review study. No audio has been generated.**
Target length 4:30–5:00. Narration is first person, about 140 words per minute.
Due before class on 2026-12-03; the instructors play the video and then ask questions.

**Sources.** Use the acceptance evidence on `origin/main` at `2d06265`, which includes PR #2. The script branch predates that merge; the paths below exist on main.
Every claim in the narration is backed by a file in the repository, and lines that contain
numbers carry an HTML comment naming the results file:

- `docs/intended-host-acceptance.md`, section "Recorded runner result" — called **[ACC]** below.
- `reports/intended-host-acceptance-v11.json`: the MIT-network pass — **[ACC-JSON]**.
- `reports/intended-host-acceptance/github-46333721931/intended-host-acceptance-v11.json`:
  the GitHub runner stop — **[GH-JSON]**.
- `reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/`: the two exported
  reports shown on screen — **[EXPORTS]**.

Record from a checkout containing `2d06265` so the on-screen evidence matches these paths.

Short names for the two exported runs used throughout:

- **COMPLETED** = `[EXPORTS]/completed/20261130T013746608947Z-sklearn-diabetes-ols-102-run-A1/`
- **BLOCKED** = `[EXPORTS]/blocked/20261130T013805404581Z-diabetes-external-validation-blocked-run-A1/`

These are the runs from the full acceptance pass, so the walkthrough, the blocked case and the
acceptance scene all describe the same recorded attempt. Open them offline: unzip, then open
`report.html` from disk in a browser, with no server and Wi-Fi off.

## Timing summary

| # | Scene | Timecode | Words | Est. seconds |
|---|---|---|---|---|
| 1 | The problem | 0:00–0:20 | 47 | 20 |
| 2 | What ReproScout does | 0:20–0:45 | 58 | 25 |
| 3 | Walkthrough: a completed run | 0:45–1:45 | 142 | 61 |
| 4 | A blocked run with partial evidence | 1:45–2:33 | 111 | 48 |
| 5 | End-to-end acceptance | 2:33–3:32 | 137 | 59 |
| 6 | Independent reviewer study | 3:32–4:13 | 97 | 42 |
| 7 | Scope and limits | 4:13–4:34 | 48 | 21 |
| 8 | Close | 4:34–4:52 | 42 | 18 |
| | **Total** | **≈ 4:52 (≈ 4:55 with the 3 s citation hold)** | **682** | **≈ 292** |

Word counts exclude the source comments. Re-time against the recorded narration, including the
3-second hold on the citation in Scene 3.

The estimates use 140 words per minute and do not include pauses. If the recorded audio
runs over 5:00, cut first from Scene 3's last paragraph, then from Scene 5's first paragraph.

---

## Scene 1 — The problem (0:00–0:20)

**Narration**

> Hello, I'm Weibing Wang, and this is ReproScout, my individual project for MIT one point one two five. When a program says it reproduced a scientific result, a reviewer still has to ask: did the original code really run, and does its output actually support the answer?

**On screen**

- Title card: "ReproScout — evidence-linked review of scientific reproductions · Weibing Wang · MIT 1.125".
- Fade to the top of COMPLETED `report.html` (the run header, with the line "Execution
  completion, semantic support, source integrity, and answer correctness are separate
  assessments.").

---

## Scene 2 — What ReproScout does (0:20–0:45)

**Narration**

> ReproScout takes a prepared project: original code, data, research questions and a pinned environment. It runs the author's code in an offline Docker sandbox, retains execution output, and links each candidate answer to its cited evidence for a reviewer to judge. Reviews record who made them, and the review and retained evidence export as a portable offline report.

**On screen**

- A three-box diagram: Prepared project → Original code in an offline sandbox → Evidence,
  review and offline report. Reuse the Scene 02 graphic from the midpoint video
  (`deliverables/video-demo/storyboard.json`, scene 02) if it still matches.
- Caption: "Prepared projects only. Importing a repository does not resolve its dependencies."

*Sources: README.md "Demonstrated contribution and scope"; README.md "What works" (no runtime
network); `docs/video-demo-production.md` "Product story".*

---

## Scene 3 — Walkthrough: a completed run (0:45–1:45)

**Narration**

> Here is a completed run of an unchanged scikit-learn diabetes regression example. It comes from my acceptance run. I've unzipped the exported report and opened it straight from disk. The app isn't running, and this laptop is offline.
>
> The second question asks for the test mean squared error. The candidate answer is two thousand five hundred forty-eight point zero seven. <!-- [ACC-JSON] runs → completed answers 938.24 / 2548.07 / 0.47; COMPLETED/artifacts/step-003.stdout.txt line 3 --> I click its citation, and it opens the retained output at line three. I can check the metric, value and context myself, instead of trusting a generated sentence.
>
> Next, source integrity. The audit checked all four inventoried input files against their hashes, and none changed. <!-- COMPLETED/source-audit.json: checked_files 4, unchanged true -->
>
> Each question also has a saved review. These say "automated": a script wrote them and only checked that the cited line contains the value. ReproScout records whether a reviewer is a human, an assistant or a script.

**On screen**

1. Finder: the unzipped COMPLETED folder; double-click `report.html`. Show the browser address
   bar starting with `file://` and the Wi-Fi menu turned off.
2. Scroll to Q2. Hold on the candidate `2548.07` and its citation link.
3. Click the citation. It opens `artifacts/step-003.stdout.txt.html#L3`; line 3 is highlighted:
   `Mean squared error: 2548.07`. Hold for 3 seconds. **This is the interaction the instructors
   praised, so give it room.**
4. Back. Scroll to "Input and source integrity". Highlight `"unchanged": true` and
   `"checked_files": 4` (or show `source-audit.json` side by side).
5. Scroll to the Q2 review line: `supported (automated: reproscout-intended-host-acceptance
   (scripted check)) — Automated string check … Metric, object and unit agreement were not judged
   by a human.` Underline "automated" and "not judged by a human".

*Optional insert (2–3 s, no extra narration):* the midpoint app's review screen
(`deliverables/online-review-v10.png`) to show that the same review fields exist in the
authenticated app. Keep the label "Development host, earlier run (v10)" visible for the whole insert. It shows
that the review fields exist, not the v11 `automated` reviewer state; use the v11 export for that.

*Sources: [ACC] Mac mini table, "Completed run" row; [ACC] "Reviews are automated, not human";
COMPLETED `report.html`, `source-audit.json`, `review-assessment.json`.*

---

## Scene 4 — A blocked run with partial evidence (1:45–2:33)

**Narration**

> Not every reproduction finishes, and a failure should still be useful. This second project is a small fixture I wrote for acceptance testing; it isn't real science. It prints some internal results, then tries to download a data file its release left out, and the offline sandbox makes that fail.
>
> ReproScout marks the run blocked and gives no answer, but it keeps the partial output and the error traceback. blocker dot json names the cause, an offline dependency, cites the URL error on line forty-three, <!-- BLOCKED/blocker.json evidence line_start 43; [ACC] "Blocked run" row --> and proposes a next action: provide the missing data in a newly prepared input, and keep this attempt. The source audit still shows the inputs unchanged.

**On screen**

1. Open BLOCKED `report.html` offline. Hold on the outcome "blocked" and the two questions with
   no answer (review: `uncertain (automated …)`).
2. "Partial output": click into `artifacts/step-003.stdout.txt.html`. Highlight
   `[2/3] Internal fit coefficient: 938.24`, `[2/3] Internal test mean squared error: 2548.07`
   and `Wrote partial result /results/internal_fit.txt`. Caption: "Partial output from a failed
   execution — not verified."
3. Follow the blocker citation to `artifacts/step-003.stderr.txt.html#L43`:
   `urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>`.
4. Show `blocker.json` in a text editor: `"kind": "offline_dependency"`, the evidence entry
   (`step-003.stderr.txt`, line 43), and `next_action`.
5. Back in `report.html`: "Input and source integrity", `"unchanged": true`.
6. Caption for the whole scene: "Synthetic acceptance fixture. The blocker is intentional; the
   download URL is on the reserved example.org domain."

*Sources: [ACC] "The two examples" and "Blocked run" row; BLOCKED `blocker.json`,
`artifacts/step-003.stdout.txt`, `artifacts/step-003.stderr.txt`.*

---

## Scene 5 — End-to-end acceptance (2:33–3:32)

**Narration**

> You asked for one clean install and review on the intended host. I wrote a driver that follows the README on a fresh machine, then uses only the app's web API: import, run, review, export, restart, and check the exports offline.
>
> On the documented target, a fresh GitHub-hosted Ubuntu runner, the locked install, the doctor check, all one hundred sixty-three tests and the image pull passed. <!-- [GH-JSON] tests.counts.passed = 163; [ACC] GitHub runner table "Passed" row --> Then the first model call failed. My model gateway, MIT Parley, is only reachable inside MIT. So the run stopped there, before the blocked example, with zero settled model calls. <!-- [GH-JSON] runs.completed.model_calls = 0; cost_estimated_usd = 0.0; worker log records one unsettled request; actual charges unverified -->
>
> I then ran the same driver inside MIT, on a Mac mini, with the Linux containers emulated. All forty-one gates passed in a single attempt, including the blocked run. <!-- [ACC-JSON] status passed, 41 gates; [ACC] Mac mini table "Status" row --> That isn't the documented target, and one attempt isn't a reliability measurement.

**On screen**

1. `docs/intended-host-acceptance.md` on GitHub, scrolled to "Recorded runner result". Two
   panels side by side:
   - **Left — GitHub runner 46333721931 (documented target):** the GitHub Actions run page or
     the [ACC] table. Highlight the "Passed" row (uv sync, doctor, pytest 163 passed, image pull),
     then the "Why it stopped" row (`APIConnectionError`, `terminal_network_failure`), with a caption: "0 settled calls; $0 estimated usage cost; actual charges unverified".
     Badge: "failed — provider unreachable".
   - **Right — Mac mini, MIT network (not the documented target):**
     `reports/intended-host-acceptance-v11.json` in an editor or GitHub's JSON view.
     Highlight `"status": "passed"`, the `"gates"` object (41 entries, all `true`) and the
     `"scope"."host"` string that begins "NOT the documented deployment target".
2. Brief cut to `scripts/intended_host_acceptance.py` or a list of the API calls (import →
   run → review → export → restart) from [ACC] "What the run does", step 7.
3. Caption: "Loopback server, not a public hosted service. Reviews scripted (automated).
   One attempt per host."

*Sources: [ACC] "Scope of what has been shown", both runner tables, "What this does and does not
show"; [ACC-JSON]; [GH-JSON].*

---

## Scene 6 — Independent reviewer study (3:32–4:13)

Numbers come from `reports/independent-review-study.json` (round `web-guided`, which holds only
the first-exposure reviewer W2, `main_totals`) and the interpretation from
`docs/independent-review-study.md`. W1 is the pilot participant repeating the cases
(`repeat_participants`); mention it only as a repeat, never as a second independent reviewer.

**Narration**

> You also asked whether independent researchers can use these reports. A one-person pilot on static pages showed the task wasn't clear, so I built a guided study mode. <!-- docs/independent-review-study.md "Pilot (static pack, n = 1)" --> Then a first-time reviewer did five cases, with no hints. <!-- JSON rounds.web-guided: participants 1, main_totals.hints_given 0 --> They caught modified author code and a coefficient cited as a median; I scored two main cases Y, two partial. <!-- per_case case-2, case-4 Y; main_totals.judgement Y 2 / partial 2 / N 0 --> They stalled on a blocked run's next step and on explaining a figure. <!-- per_case case-3, case-5 partial --> The pilot participant repeated the cases and received the same scores; that repeat is reported separately. <!-- repeat_participants.rounds.web-guided --> With one first-time reviewer, this is formative: it finds problems, nothing more.

**On screen**

1. The study-mode start page: task, four-step checklist, participant-code field. (≈ 6 s,
   during the first two sentences.)
2. A case page with the status strip (answer present, original execution, author inputs
   unchanged/changed, blocker) and the checklist above the evidence. Use case-2, with the
   source-integrity panel showing the changed author file. (≈ 12 s.)
3. The "web-guided, first exposure" per-case table from `docs/independent-review-study.md`,
   highlighting the case-2 and case-4 rows (Y) and the case-3 and case-5 rows (partial). (≈ 12 s.)
4. Caption for the whole scene: "Formative study: 1 first-time reviewer; the pilot participant's
   repeat shown separately. Author-facilitated and author-scored. No comparison with an ordinary
   review workflow."
5. No participant names, faces, voices or session recordings.

**Where to capture the study-mode screens** (facilitator host, which has the gitignored
`private/review-study/` files):

```bash
uv run python scripts/build_review_study_workspace.py \
    --spec private/review-study/case-spec.json --out private/review-study/workspace
uv run reproscout serve --study private/review-study/workspace \
    --study-log private/review-study/recording-sessions --port 8765
```

Open `http://127.0.0.1:8765`, enter a participant code such as `recording`, and do not
submit any case. `--study-log` keeps the recording out of the real session logs.

*Sources: `reports/independent-review-study.json`; `docs/independent-review-study.md`
("Summary", "Web-guided results", "Limitations"); `deliverables/review-study/protocol-template.md`.*

---

## Scene 7 — Scope and limits (4:13–4:34)

**Narration**

> On scope: ReproScout is an evidence-linked review workflow for prepared projects. It doesn't reproduce arbitrary papers automatically, it isn't publicly hosted yet, and I haven't shown that it makes researchers faster or more accurate. Earlier lesson experiments did not establish a benefit and are kept as historical research.

**On screen**

- A plain text card with four lines:
  - "Shown: answer → retained output, source integrity, attributed review, offline report, blocked-run evidence."
  - "Not shown: arbitrary papers, public hosting, researcher speed or accuracy."
  - "Lesson experiments: no established benefit; historical research."
  - "Pass on the documented target: still needed."
- Optional: README.md, the "Demonstrated contribution and scope" paragraph and the
  "Historical research" heading below it.

*Sources: README.md "Demonstrated contribution and scope" and its lesson paragraph;
`audits/aris/RESULT_TO_CLAIM.md` R1 (no) and P1 ("Not supported" list);
`audits/aris/FINAL_STRETCH_PLAN.md` §4.*

---

## Scene 8 — Close (4:34–4:52)

**Narration**

> Next, I want a full pass on the documented target with a model provider it can reach, more independent review sessions, and negative tests of the execution boundary. Keep the original computation, show the evidence, and record who judged it. Thank you.

**On screen**

- The COMPLETED report with the stdout citation open (same frame as Scene 3, step 3).
- End card: repository URL `github.com/Wuhubing/reproscout`, the read-only evidence website
  `wuhubing.github.io/reproscout`, "Weibing Wang · MIT 1.125".

*Sources: [ACC] "What this does and does not show" (a GitHub-hosted run would need a different
provider); `audits/aris/RESULT_TO_CLAIM.md` R2 "Next" (negative integration cases) and P1 "Next".*

---

## Claims the video must not make

- Public hosting of the execution app (the website is a read-only archive).
- Any speed, accuracy or usability benefit for researchers.
- General reproduction of arbitrary papers or repositories.
- A lesson effect, or that lessons were tested as the only intervention.
- That the full pass ran on the documented amd64 Linux target, or that it measures reliability.
- That the automated or assistant reviews are human validation.
- That the review study shows usability, or that the improvement over the pilot comes from any single change.

---

## Likely Q&A

**1. Why didn't the GitHub run complete?**
Everything before the model call passed on the GitHub runner: the locked install, `doctor`, 163
tests, the frontend rebuild and the image pull. The first model call failed with a connection
error because MIT Parley is only reachable from the MIT network, so the blocked example never ran.
The ledger recorded zero settled calls and zero estimated model cost, with one unsettled request;
actual provider charges were not verified. A full pass on that runner needs a provider it can
reach; that is the next acceptance step.
<!-- [ACC] GitHub runner table; [GH-JSON] runs.completed.model_calls = 0, cost_estimated_usd = 0.0; github-46333721931/worker-sklearn-diabetes-ols-102.log (one unsettled request, charges unverified) -->

**2. Why does the Mac mini run count for anything if it isn't the target?**
It shows that the whole import → run → review → export → restart path works against the real
provider, including a blocked run, with all 41 gates computed from measured values. It doesn't
show that the documented amd64 Linux deployment passes end to end, because the containers ran
under emulation on Apple Silicon. Together, the two runs cover the target's install and the full
path, but not both on one host.
<!-- [ACC-JSON]; [ACC] "What this does and does not show" -->

**3. What is synthetic in what you showed?**
The blocked project is a fixture I wrote for acceptance; its missing file and its download
failure are intentional, and the URL is on the reserved example.org domain. The reviews in the
acceptance run were written by a script and are labelled `automated`. The diabetes example is
the unchanged upstream scikit-learn example, and its numbers come from a real run.
«If the narration is generated with the authorized cloned voice, add: the narration voice is
synthetic, generated from my own reference recording.»
<!-- [ACC] "The two examples", "Reviews are automated, not human"; docs/video-demo-production.md -->

**4. What does "verified execution" mean, and what doesn't it mean?**
In the version-six experiments, a run counted as verified original execution when the agent
could execute only hash-checked original author entry points through controller wrappers, and
every non-null answer cited output from a successful execution in that same run. It is a check of
execution restrictions and output lineage. It does not mean the answer is semantically correct
or that the paper was fully reproduced; that takes a separate review.
<!-- audits/aris/RESULT_TO_CLAIM.md R2; README.md v0.6.0 section -->

**5. What did the lesson experiments show?**
They did not establish that failure-derived lessons improve reproduction success. Results were
mixed across versions, the later versions also changed the tools, and the tasks had been seen
before, so the comparisons cannot isolate a lesson effect. They also don't show that lessons
never help; that would need a fresh cohort where the lesson text is the only difference.
<!-- audits/aris/RESULT_TO_CLAIM.md R1; README.md "Historical research" -->

**6. How do you know the agent didn't just make up the number?**
The answer has to cite a line in output retained from this run, and the report links that
citation to the exact line, so anyone can open it and read the value. The source audit checks
that the inventoried inputs were unchanged. That shows where a number came from; whether it
answers the question correctly is still the reviewer's judgment.
<!-- [ACC] Gates "Links and citations", "Input audit" -->

**7. How did you test with users?**
Two people who had not built ReproScout, a classmate and my roommate. The classmate first took a
static-pack pilot; my roommate then reviewed the five cases in the app's study mode as a
first-time reviewer. The app showed the task, a checklist and a status strip on every case, and
hid the scorer's verdict; I gave no hints. My roommate caught the modified author code and the
coefficient cited for a median; of the four main cases I scored two Y and two partial under the
rubric, with weak spots on the blocked run's next step and on saying what in a figure supported
the answer. The classmate also repeated the cases in study mode that evening and scored the
same, but as a repeat, not an independent first look. It is formative, one first-time reviewer,
with no comparison workflow.
<!-- reports/independent-review-study.json rounds.web-guided and repeat_participants; docs/independent-review-study.md "Web-guided results" -->

**8. Why did the pilot fail?**
The pilot used static report pages with the task on a separate sheet, two report layouts and
the scorer's "Correct = True" visible, and an AI chat assistant facilitated. The participant
didn't know what to look for, accepted every row that showed "Correct", and I scored all four
main cases N. That is why I built study mode. The same person did much better when repeating
the cases in study mode, but they had already seen the cases and the pilot chat had shown the
case types, so that improvement says little about the redesign.
<!-- docs/independent-review-study.md "Pilot (static pack, n = 1)", "Limitations" -->

**9. Who scored it?**
I did. I wrote the cases and a rubric before the sessions, facilitated the web round (an AI chat
assistant facilitated the pilot), and scored each answer in both rounds
Y, partial or N; a decision alone never earns Y. So the scoring isn't blind, the sample is two
people I know (one of them twice), and the cases are mine. The public write-up contains case descriptions, a summary of the scoring criteria, per-case tables and scorer notes; the full rubric, case key and complete session records remain private.
<!-- docs/independent-review-study.md "Design" (Scoring), "Limitations" -->

**10. What would you do next?**
First, a full acceptance pass on the documented Linux target with a reachable model provider,
then a real hosted deployment. Second, more independent review sessions with recruited, unfamiliar reviewers and someone else scoring, plus the three study-mode changes the sessions pointed to: a selectable next step for blocked runs, a one-sentence "why", and asking which part of a figure supports the answer. Third,
negative tests of the execution boundary, such as modified files, injected arguments and stale
citations. A new lesson experiment is worth doing only with a fresh, unexposed cohort.
<!-- audits/aris/RESULT_TO_CLAIM.md R2 "Next", R1 "Next experiment"; FINAL_STRETCH_PLAN.md "Deferred" -->

**Short follow-ups, if asked**

- *Was the Mac install a cold install?* It used a fresh clone and virtual environment with a
  warm uv download cache. <!-- docs/intended-host-acceptance.md "Scope of what has been shown" and Mac mini table -->
- *Do the hashes prove the inputs never changed during execution?* They were checked before
  dispatch and audited afterward; this does not prove continuous immutability.
  <!-- audits/aris/RESULT_TO_CLAIM.md R2 "Not supported" -->

---

## Recordings and inputs needed from the author

1. **Use the merged evidence.** PR #2 is already on main at `2d06265`; record [ACC], [ACC-JSON], [GH-JSON] and [EXPORTS] from that revision or a descendant.
2. **Screen recordings to capture** (1920 × 1080):
   - Scene 3: COMPLETED `report.html` opened from disk with Wi-Fi off; click the Q2 citation to
     `step-003.stdout.txt.html#L3`; scroll to source integrity and the automated review line.
   - Scene 4: BLOCKED `report.html`; partial stdout; the stderr link to line 43; `blocker.json` in
     an editor.
   - Scene 5: the GitHub Actions page for run 46333721931 (or the [ACC] table) and
     `reports/intended-host-acceptance-v11.json` with the gates and scope visible.
   - Scene 6: the study-mode start page and a case page with the status strip (case-2), from
     `serve --study` as described in Scene 6; then the web-guided per-case table in
     `docs/independent-review-study.md`.
   - End card and title card.
3. **Scene 6:** filled from the finished sessions (Alternative A). Re-check the numbers against
   `reports/independent-review-study.json` if the summarizer is rerun.
4. **Voice:** decide whether to record in your own voice or reuse the authorized Qwen cloned
   voice from the midpoint (`docs/video-demo-production.md`). If cloned, keep the disclosure in
   the description and Q&A 3. No audio has been generated for this draft.
5. **Title and description:** update `deliverables/video-demo/youtube-upload.txt` (or add a
   final-video version) with chapters matching the scene timecodes above, and fill the Project
   Final (Video) column of the course sheet (`docs/first-delivery.md`, "Course submission").
