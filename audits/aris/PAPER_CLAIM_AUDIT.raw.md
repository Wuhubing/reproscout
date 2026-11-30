**Overall verdict: FAIL.**

The core outcome counts, costs, times, paired comparisons, and transition arithmetic reconcile with the supplied results. I found:

- **A numerical wording error in two documents:** “thirty run-level successes” should be **thirty B runs**; B succeeded in **20**.
- **A configuration contradiction:** the README says A and B use the same tools, whereas v6 deliberately changes B’s tools and validation.
- **An overstated development-only description:** the README’s lesson-development description does not acknowledge the test-informed revisions recorded in the freezes.
- **Evidence gaps:** several artifact, validation, deployment, and video claims cannot be verified from the permitted files.

I compared all **309 retained formal attempts** across v1–v6 with their corresponding `summary.json` files; none differed on their shared fields. No best-repeat cherry-picking, incorrect displayed rounding, or incorrect reported numerical delta was found. Subgroup counts lacking task-label mappings remain unverified.

Only the specified paper/evidence files and permitted per-run summaries were used. Nothing under `audits/` or `.aris/` was read. `missing_evidence` means the supplied evidence does not establish the claim; it does **not** mean the claim is necessarily false.

For compactness, related values within a sentence or table row are audited together. Identical claims repeated across documents list multiple locations. Quotes retain the source wording, with line breaks normalized. Version labels, task identifiers, URLs, ports, and course identifiers are not treated as measured quantities.

The location abbreviations refer to these files:

- **README:** [README.md](/Users/ww/orca/workspaces/reproscout/hogfish/README.md)
- **Results:** [docs/results.md](/Users/ww/orca/workspaces/reproscout/hogfish/docs/results.md)
- **Comparison:** [docs/controller-comparison.md](/Users/ww/orca/workspaces/reproscout/hogfish/docs/controller-comparison.md)
- **Delivery:** [docs/first-delivery.md](/Users/ww/orca/workspaces/reproscout/hogfish/docs/first-delivery.md)
- **AB:** [docs/ab-interpretation-v6.md](/Users/ww/orca/workspaces/reproscout/hogfish/docs/ab-interpretation-v6.md)
- **Lessons:** [docs/lessons-analysis.md](/Users/ww/orca/workspaces/reproscout/hogfish/docs/lessons-analysis.md)

The following aliases specify `evidence_file` exactly; subsequent suffixes identify JSON fields.

| Alias | Evidence file |
|---|---|
| R1–R6 | `experiments/prepared-v1/results.json` through `experiments/prepared-v6/results.json`, respectively |
| Z4–Z6 | `experiments/prepared-v4/freeze.json` through `experiments/prepared-v6/freeze.json`, respectively |
| C | `reports/controller-comparison.json`; `C[v]` means `version_totals["prepared-v{v}"]` |
| F | `reports/fidelity-outcomes-v6.json` |
| S | `reports/semantic-review-v6.json` |
| E | `reports/controlled-execution-audit-v6.json` |
| P4–P6 | `reports/paired-outcomes-v4.json` through `reports/paired-outcomes-v6.json`, respectively |
| B | `reports/baseline-decline-v5.json` |
| D | `reports/development-v6-acceptance.json` |
| I | `reports/run-index.json` |
| O | `reports/online-acceptance-v10.json` |
| X | `reports/new-project-export-check-v9.json` |
| W | `reports/workspace-acceptance-v8.json` |
| V | `reports/product-delivery-validation.json` |
| K | `configs/pilot.json` |
| KP | `configs/product.json` |
| M | `manifests/cohort.json` |
| Summary(run_id) | `reports/runs/{run_id}/summary.json` |

Here is the README claim ledger. “—” in `details` means no qualification is needed.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 1 | README:5; Delivery:10,17–18 | “Watch the 4:26 product demonstration”; “the duration is 4:26” | 4:26 | None supplied | No duration measurement | missing_evidence | Video/storyboard/browser-verification evidence is outside the supplied set. |
| 2 | README:7,11 | “the authenticated execution app has been verified on the development host”; “Public execution hosting is pending a server” | Development acceptance; public hosting pending | O | `authenticated_browser_workflow="passed"`; `public_deployment="pending_server_access"` | exact_match | — |
| 3 | README:9; Delivery:29–30 | “a successful real Docker acceptance run”; “The separate GitHub Actions acceptance record verifies the fixed Docker/controller integration.” | Successful GitHub Actions acceptance | None supplied | No GitHub Actions acceptance record | missing_evidence | Browser acceptance is not evidence of the separate CI run. |
| 4 | README:19 | “they do not establish a consistent lesson benefit” | No consistent benefit | R2–R6; Z6 | B−A solved totals: −2,+1,−4,+6,−4; v6 combines interventions | exact_match | The direction changes across versions, and v3 is infrastructure-invalid. |
| 5 | README:21–23 | “It uses **Inspect AI as infrastructure**, not an existing benchmark task. It does not fork or invoke `inspect_evals/core_bench` or the original CORE-Agent harness.” | Infrastructure and implementation provenance | R1–R6 | Framework version recorded; no implementation/import provenance | missing_evidence | These implementation assertions require source or dependency evidence not supplied. |
| 6 | README:27 | “Independent loading and preparation of official CORE-Bench train/test capsules.” | Official training/test scope; independent preparation | M; I; R6 | Five development IDs; fifteen formal IDs; `official_train`/`official_test` splits | ambiguous_mapping | Split/task scope matches; independent loading/preparation is not established by these records. |
| 7 | README:28,105–107 | “Archived author images pinned by digest” | Digest-pinned images, including the displayed SHA-256 | Z6 | Individual manifest filenames/hashes, but no supplied image-manifest contents | missing_evidence | Cannot verify the displayed image digest or every runtime image pin. |
| 8 | README:29; Results:4 | “No runtime network, privileged mode, host directory mounts, or Docker socket.”; “execution is offline” | Sandbox isolation properties | R6; KP | Pre-provisioning limitations; `execution_policy="author_only"` | missing_evidence | Neither author-only policy nor summary limitations establish network, mount, privilege, or socket settings. |
| 9 | README:30 | “Inspect ReAct with project-owned shell, file, image/PDF, and evidence submission tools.” | Agent/tool implementation scope | E; D | Dispatch audit and parity boolean | missing_evidence | Full tool inventory, schemas, and ReAct implementation are absent. |
| 10 | README:31 | “External answer scoring, per-call usage accounting, and request cost reservations.” | Scoring/accounting/reservation capabilities | R6; K | Named external scorer; run costs; model budget and pricing | ambiguous_mapping | Scoring and estimated run costs are recorded; per-call usage and reservation ledgers are not supplied. |
| 11 | README:32–33 | “Original logs, controller-owned evidence snapshots, source-integrity checks, a SQLite event index, and portable HTML reports.” | Retained artifact types | I; C; S | 368 indexed runs; integrity aggregates; artifact references | ambiguous_mapping | These corroborate parts of the claim, but do not inventory or validate all logs, snapshots, SQLite indexes, and portable HTML files. |
| 12 | README:34 | “Experiment freeze verification and resumable A/B repetition orchestration.” | Freeze verification and resumability | Z4–Z6; R4–R6 | Frozen manifests; two repeats; retry policy; completed matrices | ambiguous_mapping | Experiment structure is evidenced; a full freeze-verification result and resumability test are not supplied. |
| 13 | README:36–38 | “the controller pre-provisions the author environment”; “Image downloads occur before the sample clock and are recorded separately.” | Prepared environment; download exclusion from timing | R6 `runs[].limitations`; C | “Pre-provisioned environment, not unchanged Medium”; recorded sample/calendar times | ambiguous_mapping | Prepared-environment scope matches. Image-download timing and separate download records are absent. |
| 14 | README:42–44 | “All **60 scientific A/B cells**”; “**A 24/30, B 20/30**”; “v5 run scored A 20/30 and B 26/30; v4 scored A 25/30 and B 21/30” | 60; v6 24/30,20/30; v5 20/30,26/30; v4 25/30,21/30 | R4–R6 | Exactly those counts; 30 selected runs per arm/version | exact_match | Recomputed from all selected runs. Freeze preservation is audited separately in claim 29. |
| 15 | README:44–45; Results:138; AB:14; Lessons:63–66 | “repeated samples on fifteen exposed tasks, not a new held-out generalization result or proof of a causal lesson effect” | Fifteen exposed tasks; restricted inference | Z6; R2–R6 | Fifteen prior-evaluated IDs; same formal cohort; two repeats; combined intervention | exact_match | — |
| 16 | README:47–51 | “it can execute only hash-verified original author files”; “It cannot supply replacement scientific code, formulas, loaders or interpreter arguments. Numeric strings, booleans and nonfinite numbers are rejected.” | Capability restrictions and specific type rejection | E; F; Z6 | 30/30 observed B dispatches match original-file dispatch; 29 compliant submissions; zero accepted violations | ambiguous_mapping | Observed dispatch/compliance matches. Full capability impossibility and rejection of each named type require schemas, implementation, or specific negative tests not supplied. |
| 17 | README:51; AB:14 | “A retains the exact v5 prompt and four tool schemas”; “A's model-facing prompt and four tool schemas are exactly unchanged from v5.” | Four schemas; exact prompt/schema parity | D; Z6 | `checks.A_prompt_and_tool_parity=true`; hash of an unprovided parity report | ambiguous_mapping | Parity is asserted by acceptance; the four-schema count and compared prompt/schema bytes are unavailable. |
| 18 | README:52 | “model, scorer, resource limits, transport and sandbox are unchanged” | v5/v6 common configuration components unchanged | Z5; Z6; K; R5–R6 | Identical frozen pilot, scoring, network, and sandbox hashes; same recorded model | exact_match | Matches frozen configuration identities. Effective per-run resource allocation is not separately logged. |
| 19 | README:54–58; Comparison:37; Lessons:20–21; AB:28 | “B has 29/30 typed submissions, 0 accepted type violations, 1 missing submissions and 8 runs with null answers”; “`{'verified_original_execution': 22, 'unverified': 7, 'violated': 1}`”; “20/30” | B 29/30;0;1;8;22/7/1; joint20/30 | F `groups.B` | Exactly 29,0,1,8; statuses22/7/1; solved-and-verified20; runs30 | exact_match | — |
| 20 | README:59–62; Comparison:39; Lessons:21–24; AB:30 | “not full scientific coverage or semantic interpretation”; “unverified does not mean zero faithful reproductions” | Mechanical audit only; A unverified is not measured zero fidelity | F `scope`; E `scope`; S `scope` | Explicitly the same limitations; A unverified30 | exact_match | — |
| 21 | README:64–65 | “ten scientific cells plus one retained setup failure: A 4/5, B 3/5” | 10 scientific;1 setup failure; A4/5,B3/5 | D; Z6 development summaries | Scientific10; attempts11; A4 solved/5 scientific; B3/5 | exact_match | A has six attempts because one setup failure precedes its scientific retry. |
| 22 | README:65–67 | “A's extra notebook success replaced a loader in memory; B preserved the missing-input blocker”; “All B typed submissions and provenance checks passed, with three verified original-execution successes.” | Loader caveat; B5/5 type/provenance checks;3 verified successes | D; development summaries | Loader-replacement caveat; B compliant5, provenance true5, verified successes3 | exact_match | — |
| 23 | README:67 | “The predeclared gate was not lowered.” | Prior declaration; no lowered gate | D | `gate_changed_after_results=false`; scientific gate passed | ambiguous_mapping | No change is directly recorded. Prior declaration and the original threshold are not supplied. |
| 24 | README:68 | “48 software tests” | 48 passed | D; Z6 | `software_test_count=48`; `software_tests_48_passed=true` | exact_match | — |
| 25 | README:68–69 | “two final offline wrapper probes passed; the initial failed plotting fixture is also retained” | Two final probes; one initial failed probe retained | D | `notebook_and_R_wrappers_passed=true`; initial failed probe explicitly retained | ambiguous_mapping | Two wrapper classes and the retained failure are documented; two individual final offline probe records are not supplied. |
| 26 | README:71–74 | “six regressions and one gain”; “Wrong output selection, a contradiction of computed medians, reimplemented calculations and failure to submit” | Six regressions; one gain; descriptive mechanisms | B | `regressions=6`, `gains=1`; seven transition observations with those mechanisms | exact_match | Report explicitly disclaims causal attribution. |
| 27 | README:76–78 | “All 60 formal attempts, 0 infrastructure failures”; “368 portable reports” | 60;0;368 | R6; I; summaries | 60 attempts; zero infrastructure attempts; 368 unique index entries and summaries | exact_match | Report/run count matches. Portability itself is not certified merely by counting summaries. |
| 28 | README:78–79 | “Estimated formal model cost: $1.64149; calendar interval: 138.03 minutes.” | $1.64149;138.03 min | R6; C[6] | $1.6414878;8282 seconds | rounding_ok | Cost rounds to five decimals;8282/60 rounds to138.03. |
| 29 | README:42,79–80; Comparison:3,90; Lessons:106 | “under one unchanged freeze”; “506 frozen file hashes remained unchanged”; “All 506 host freeze hashes remain unchanged” | One unchanged freeze;506 unchanged hashes | Z6 `files` | 506 expected hashes; no complete post-run comparison | missing_evidence | Inventory size506 matches. I could rehash the11 permitted files represented in this manifest, and all11 matched; that does not verify all506. |
| 30 | README:89–91 | “Requirements: Python 3.12”; “Docker Compose v2”; “an amd64 author image; Apple Silicon needs Docker's amd64 emulation” | Runtime/platform requirements | None supplied | No dependency/platform validation record | missing_evidence | These requirements cannot be verified from the listed result/config files. |
| 31 | README:101–103 | “downloads only the official training metadata and the small CULP capsule, verifies checksums, excludes supplied results, and keeps reference answers in ignored `private/`” | Preparation/input-exclusion scope | M; I | CULP development runs and task splits; no preparation or exclusion log | missing_evidence | Download scope, checksum validation, exclusions, and Git-ignore behavior are not evidenced. |
| 32 | README:117–119 | “The key is read in memory, never copied into the repository or passed to the task container”; “No key is bundled.” | Credential handling/absence | None supplied | No credential-boundary validation or repository inventory | missing_evidence | Not inferable from successful runs. |
| 33 | README:121–123 | “`validate` uses a deterministic solver, not an LLM. It checks the runtime, network, credential/socket absence, empty results, command termination, and original author execution.” | Deterministic validation and listed checks | None supplied | No matching deterministic-validation record | missing_evidence | Acceptance reports do not enumerate these checks. |
| 34 | README:156–158 | “`gpt-5.4-mini-2026-03-17`, low reasoning”; “at most 20 calls and 30 minutes per sample”; “180-second timeout” | Model;low;20;30min;180sec | K | Exact model;`reasoning_effort="low"`;20;1800sec;180sec | exact_match | — |
| 35 | README:156–157 | “one model request at a time” | Concurrency1 | K; summaries | No concurrency setting/trace | missing_evidence | Run-level call counts do not prove serial requests. |
| 36 | README:161–163 | “checked on November 17, 2026: $0.75/M uncached input tokens, $0.075/M cached input tokens, and $4.50/M output tokens” | Date;0.75;0.075;4.50 | K `pricing`, `pricing_checked` | `2026-11-17`;0.75;0.075;4.5 | exact_match | Matches recorded pricing assumptions; this is not an independent historical provider-price verification. |
| 37 | README:164–167 | “a 60,000-token input cap and a 2,048-token margin”; “separate from the provider model context window” | 60000;2048;controller cap | K | `max_input_tokens=60000`;`token_count_margin=2048`;native request counting | exact_match | — |
| 38 | README:169–170 | “Inspect reports uncached input and cache-read tokens separately; both are included correctly in our ledger.” | Correct token-category accounting | K; R1–R6 | Separate prices and estimated costs; no per-call token-category ledger | missing_evidence | Total costs reconcile with recorded cost fields, but cannot be recomputed from token usage in the supplied files. |
| 39 | README:180 | “The release passes 31 software tests and 13 deterministic environment checks.” | 31;13 | D; V; W | Software counts48,56,65 for other documented validations; no13-check record | ambiguous_mapping | “The release” is unspecified. No supplied record establishes31 tests or13 checks; other release counts must not be substituted. |
| 40 | README:187–188 | “a frozen, human-readable lessons file derived only from development runs” | Development-only derivation | Z5; Z6 | Z5: test-informed revision after four adverse-pair analyses; Z6: test-informed exposed-task revision | scope_overclaim | Does not accurately describe the retained revisions as a whole. If describing only the original plan, identify that historical scope explicitly. |
| 41 | README:188 | “A and B use the same model, tools, budget, and task inputs.” | Same A/B tools/settings | Z6; E; K | Common pilot/task cohort; explicitly different B capabilities and submission enforcement | config_mismatch | The tools claim is false for v6. Shared model/budget/task scope does not remove that difference. |
| 42 | README:189 | “No held-out trace contributes new lessons during a comparison.” | No within-comparison lesson updates | Z4–Z6 | One frozen lesson digest per experiment | ambiguous_mapping | Frozen design supports the intended rule; supplied summaries do not contain actual per-request lesson text or a full post-run freeze verification. |
| 43 | README:191–193 | “Failure labels are provisional operational diagnoses, not an independently validated attribution study”; “a local research tool, not a multi-user service or a general promise to reproduce arbitrary papers” | Limited diagnosis/product scope | R6; S; O; W | No independent human annotations; development acceptance; public deployment pending | ambiguous_mapping | Diagnosis/generalization limitations match. “Not a multi-user service” is not established by the listed configuration evidence. |
| 44 | README:150–152 | “Answer correctness, source integrity, evidence availability, and semantic support are separate checks”; “Missing or failed runs are retained, not silently removed.” | Separate outcomes; retained failures | R1–R6; C; F; S; I | Separate score/integrity/fidelity/semantic fields; all309 formal attempts indexed with summaries | exact_match | — |

The following claims cover the results document outside its sixty-row per-task table.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 45 | Results:3–5 | “a prepared-author-environment experiment on 15 official test capsules”; “Model and limits are recorded in the freeze.” | 15 official-test tasks; frozen settings | R6; Z6; K | Fifteen distinct IDs; all `official_test`; frozen pilot hash matches K | exact_match | Offline-execution claim is covered by claim8. |
| 46 | Results:11 | `A1 | 12/15 | $0.41021 | 2439.6` | 12/15;.41021;2439.6 | R6 `totals.A1` | 12/15;.41021235;2439.6426330850227 | rounding_ok | Standard displayed rounding. |
| 47 | Results:12 | `B1 | 10/15 | $0.42271 | 1544.2` | 10/15;.42271;1544.2 | R6 `totals.B1` | 10/15;.42270645;1544.2160892899847 | rounding_ok | Standard displayed rounding. |
| 48 | Results:13 | `A2 | 12/15 | $0.37346 | 2456.6` | 12/15;.37346;2456.6 | R6 `totals.A2` | 12/15;.373464;2456.5879290398443 | rounding_ok | Standard displayed rounding. |
| 49 | Results:14 | `B2 | 10/15 | $0.43511 | 1591.7` | 10/15;.43511;1591.7 | R6 `totals.B2` | 10/15;.435105;1591.7463194164447 | rounding_ok | Standard displayed rounding. |
| 50 | Results:16 | “Average B-minus-A solved count: **-2.0**.” | −2.0 | R6 `average_solved_difference_B_minus_A`, `totals` | −2.0; `((10−12)+(10−12))/2=−2` | exact_match | Uses both repeats. |
| 51 | Results:17–18 | “All **60** planned scientific outcomes are present; no missing cells”; “Retained infrastructure attempts: **0**” | 60;0 missing;0 infrastructure | R6; Z6 | 60 unique task/arm/repeat cells;missing[];infrastructure_attempts[];15×2×2 | exact_match | — |
| 52 | Results:19–20 | “Total selected-outcome model cost: **$1.64149**”; “All-attempt cost, including infrastructure retries: **$1.64149**.” | Both $1.64149 | R6 | Selected sum=all-attempt sum=$1.6414878 | rounding_ok | Zero infrastructure attempts makes the two totals equal. |
| 53 | Results:21 | “No earlier experiment run is counted in these totals.” | Zero reused earlier run IDs | R1–R6 | R6 run-ID intersection with each earlier experiment is empty | exact_match | — |
| 54 | Results:21–22; Comparison:41; README:80 | “Costs exclude image preparation, host compute, and development assistance.” | Formal model-cost-only scope | R6; C; K | Sum contains only formal-run estimated model costs | exact_match | No billing receipt or complete infrastructure-cost claim is made. |
| 55 | Results:19 | “A receives no lessons; B receives the rules saved in this experiment's freeze.” | A none;B frozen intervention | K; Z6 | A default `lessons=null`; B lesson digest and intervention metadata | ambiguous_mapping | Intended treatment matches; actual per-run lesson text is absent from supplied summaries. |
| 56 | Results:28 | `Python | 7/10 | 8/10` | A7/10;B8/10 | R6; I; M | No explicit per-task language mapping | missing_evidence | Cannot independently assign the tasks to this subgroup. |
| 57 | Results:29 | `R | 17/20 | 12/20` | A17/20;B12/20 | R6; I; M | No explicit per-task language mapping | missing_evidence | Subgroup membership unavailable. |
| 58 | Results:30 | `Text-labelled | 2/4 | 2/4` | A2/4;B2/4 | R6; I; M | No modality-label mapping | missing_evidence | Subgroup membership unavailable. |
| 59 | Results:31 | `Vision-labelled | 22/26 | 18/26` | A22/26;B18/26 | R6; I; M | No modality-label mapping | missing_evidence | Subgroup membership unavailable; labels would not themselves prove image-tool use. |
| 60 | Results:32–33,36 | `Newly evaluated | 0/0 | 0/0`; `Previously evaluated | 24/30 | 20/30`; “Previously evaluated capsules: 15; newly evaluated capsules: 0.” | New0;old15;old A24/30,B20/30 | Z6; R6 | All15 IDs previously evaluated; zero new; A24/30,B20/30 | exact_match | — |
| 61 | Results:35 | “Counts combine two repetitions; repeats are not independent scientific tasks.” | Two repeats | Z6; R6 | `repeats=2`; each task/arm has repeats1 and2 | exact_match | — |
| 62 | Results:37 | “Prior exposure is disclosed rather than treating repeated evaluation as new data.” | Exposed cohort | Z6; R2–R6 | All15 formal IDs reused | exact_match | — |
| 63 | Results:41–102,123 | “Inputs unchanged”; “Prepared original inputs unchanged: **59/60**; missing audits: 0.” | True59;False1;missing0 | C[6] `source_audits`; S B capsule-3262218 repeat2 | unchanged59;changed1; total60; review identifies the changed B2 run | exact_match | Per-row mapping is derived from the exhaustive aggregate plus the identified changed run, not independently rehashed per-run input bytes. |
| 64 | Results:104–106 | “A missing submission or scientific execution/context/budget failure counts as unsolved, rather than being excluded.” | Scientific failures retained | R6; F; E | All60 cells retained, including three missing-submission call-cap failures | exact_match | — |
| 65 | Results:110–112 | “The original eight unavailable selected images were revisited using the public Registry authentication protocol, manifest digest verification, cached layers, and serial pulls with bounded backoff.” | Eight images; recovery procedure | Z6 file references only | Recovery file digest, not recovery records | missing_evidence | The recovery record itself was not supplied. |
| 66 | Results:112–114 | “The original tag also worked in a control recheck after the first recovery.” | Successful control recheck after recovery | None supplied | No control/recovery event record | missing_evidence | The accompanying causal caution does not verify the underlying event. |
| 67 | Results:116–117 | “The original size-ranked selection was extended to the proposal target of fifteen held-out tasks before v2 execution.” | Fifteen; size ranking; pre-v2 timing | R2; M | Fifteen distinct v2 tasks | ambiguous_mapping | Count matches; selection rule, proposal target, and timing are not evidenced. |
| 68 | Results:117 | “The five development tasks remain fixed” | Five fixed development tasks | M; Z4–Z6 | Same five IDs in all four files | exact_match | — |
| 69 | Results:118 | “the version-specific frozen lesson text records any subsequent revision” | Frozen version-specific lesson revisions | Z4–Z6 | Different lesson hashes; revision metadata | ambiguous_mapping | Revision/digest metadata matches; actual lesson text is outside the supplied set. |
| 70 | Results:119 | “No held-out score determined task replacement.” | No score-driven replacement | R2–R6; Z4–Z6 | Same fifteen expanded-cohort task IDs | ambiguous_mapping | Stable observable cohort is verified; the selection decision process is not. |
| 71 | Results:124 | “All referenced evidence artifact hashes match their recorded SHA-256 values.” | Universal artifact hash agreement | None supplied | No complete referenced-artifact byte/hash verification | missing_evidence | Host freeze hashes are a different check. |
| 72 | Results:125 | “Formal image artifacts: **17**.” | 17 | R6; C; F; E; S | No complete image-artifact inventory/count | missing_evidence | Semantic-review image citations are not an exhaustive artifact inventory. |
| 73 | Results:126 | “`{'budget_exhausted': 7, 'solved': 44, 'code_error': 7, 'output_error': 1, 'environment': 1}`” | 7;44;7;1;1 | R6; C[6] | Solved44; call-cap failures3; no complete diagnosis histogram | missing_evidence | Total60 and solved44 match. Seven budget diagnoses cannot be equated with three top-level call-cap failures. |
| 74 | Results:127–128 | “recorded separately in reports/delivery-validation.json” | Separate software/environment/navigation validation | V | Different file: `product-delivery-validation.json`; tests56;links487;broken[] | ambiguous_mapping | No evidence that the supplied product-delivery record is the named delivery-validation record. |
| 75 | Results:129–130 | “Independent human diagnosis agreement and ten adversarial model-prompt trials remain unmeasured.” | No independent measurement; ten planned trials | R6; S | Explicitly no independent human annotations; no ten-trial plan/result | ambiguous_mapping | Human-agreement limitation matches. The planned count ten is not established. No completed-ten-trials claim is made. |
| 76 | Results:131–132 | “Two repetitions, a selected small-archive cohort, and amd64 emulation limit interpretation.” | Two; small-archive selection; emulation | Z6; R6 | Two repeats; fifteen selected IDs; no archive-size/platform fields | ambiguous_mapping | Repetition count matches; selection-size and emulation details are unavailable. |
| 77 | Results:134 | “The v0.1.0 release preserves the earlier two-task experiment.” | Two earlier tasks | R1; I | Two distinct tasks; eight runs; all eight retained | exact_match | Release packaging itself is not separately validated. |
| 78 | Results:134–138 | “contains fresh runs and frozen lessons, with real failures retained”; “V6 B is a constrained execution workflow, not merely a different lesson prompt”; “This is an exposed-cohort study.” | Fresh run IDs; retained failures; combined intervention; exposed cohort | R1–R6; Z6; I | No reused R6 IDs;16 unsolved R6 runs retained; intervention explicitly capability/type/provenance;15 exposed IDs | exact_match | — |

For claims **79–138**, the following common fields apply to **each individual record**:

- `location`: Results, “Per-task records,” at the listed line.
- `paper_text`: the exact row excerpt shown.
- `paper_value`: the tuple in that excerpt—capsule, cell, correct/total questions, solved, model cost, seconds.
- `evidence_file`: **R6 `runs[line−43]`**, plus **Summary(the same run’s `run_id`)**.
- `evidence_value`: capsule, cell, question count, and solved state match the quoted tuple; the exact raw cost and seconds appear in the final column.
- `status`: **rounding_ok**.
- `details`: costs round to five decimals and seconds to one decimal. The separately audited integrity column is covered by claim63. For claims79,110,133, the raw evaluation is `{}`: zero correct follows the disclosed missing-submission scoring convention, the two-question denominator is corroborated by other records for the same task, and `fidelity.answer_solved=false`.

| claim_id | line | paper_text / paper_value | evidence_value: exact raw cost; exact raw seconds |
|---:|---:|---|---|
| 79 | 43 | `capsule-4180912 | A1 | 0/2 | False | $0.03370 | 1128.6` | .03369675;1128.6078869169578 |
| 80 | 44 | `capsule-4180912 | B1 | 1/2 | False | $0.01699 | 412.8` | .016992149999999998;412.82116754108574 |
| 81 | 45 | `capsule-1175539 | A1 | 1/1 | True | $0.01049 | 49.1` | .0104889;49.05079266696703 |
| 82 | 46 | `capsule-1175539 | B1 | 1/1 | True | $0.02924 | 48.9` | .0292449;48.94234016700648 |
| 83 | 47 | `capsule-0921079 | A1 | 1/1 | True | $0.00661 | 72.1` | .006606600000000001;72.05801154195797 |
| 84 | 48 | `capsule-0921079 | B1 | 1/1 | True | $0.01094 | 64.5` | .010939049999999999;64.48324479104485 |
| 85 | 49 | `capsule-1624349 | A1 | 2/2 | True | $0.01924 | 98.0` | .019243200000000002;97.99665616604034 |
| 86 | 50 | `capsule-1624349 | B1 | 2/2 | True | $0.01575 | 64.3` | .01575195;64.30414545896929 |
| 87 | 51 | `capsule-9054015 | A1 | 2/2 | True | $0.02199 | 122.3` | .02199015;122.25437849992886 |
| 88 | 52 | `capsule-9054015 | B1 | 2/2 | True | $0.03222 | 79.0` | .03221715;79.0170780409826 |
| 89 | 53 | `capsule-7716865 | A1 | 0/1 | False | $0.07838 | 105.4` | .07837695;105.35215504199732 |
| 90 | 54 | `capsule-7716865 | B1 | 0/1 | False | $0.02725 | 44.5` | .027247349999999997;44.46374533302151 |
| 91 | 55 | `capsule-0504157 | A1 | 1/1 | True | $0.03202 | 58.2` | .032022150000000006;58.199900459032506 |
| 92 | 56 | `capsule-0504157 | B1 | 0/1 | False | $0.02992 | 61.3` | .029921999999999997;61.271064916974865 |
| 93 | 57 | `capsule-8807709 | A1 | 2/2 | True | $0.01321 | 30.2` | .0132087;30.225874291965738 |
| 94 | 58 | `capsule-8807709 | B1 | 2/2 | True | $0.01239 | 32.4` | .01238535;32.35130483296234 |
| 95 | 59 | `capsule-2804717 | A1 | 2/2 | True | $0.02448 | 416.8` | .024479550000000003;416.7897597081028 |
| 96 | 60 | `capsule-2804717 | B1 | 0/2 | False | $0.01820 | 235.2` | .0182037;235.20958012505434 |
| 97 | 61 | `capsule-3849634 | A1 | 1/1 | True | $0.02305 | 48.1` | .0230463;48.10341245797463 |
| 98 | 62 | `capsule-3849634 | B1 | 1/1 | True | $0.02383 | 39.4` | .02382675;39.42183279094752 |
| 99 | 63 | `capsule-1724988 | A1 | 2/2 | True | $0.02510 | 82.5` | .0251049;82.46109645802062 |
| 100 | 64 | `capsule-1724988 | B1 | 2/2 | True | $0.03237 | 79.1` | .03236715;79.09453429200221 |
| 101 | 65 | `capsule-9052293 | A1 | 1/1 | True | $0.00471 | 14.0` | .00470895;14.025171749992296 |
| 102 | 66 | `capsule-9052293 | B1 | 1/1 | True | $0.00620 | 21.2` | .0062046;21.23725329199806 |
| 103 | 67 | `capsule-2708693 | A1 | 2/2 | True | $0.03185 | 57.2` | .031849350000000005;57.23067254200578 |
| 104 | 68 | `capsule-2708693 | B1 | 2/2 | True | $0.03820 | 148.5` | .038204550000000004;148.45649637491442 |
| 105 | 69 | `capsule-4671827 | A1 | 0/1 | False | $0.05369 | 100.4` | .05369295;100.43145083403215 |
| 106 | 70 | `capsule-4671827 | B1 | 1/1 | True | $0.03441 | 106.9` | .03440655;106.8944214580115 |
| 107 | 71 | `capsule-3262218 | A1 | 1/1 | True | $0.03170 | 56.9` | .03169695;56.855413750046864 |
| 108 | 72 | `capsule-3262218 | B1 | 0/1 | False | $0.09479 | 106.2` | .09479325;106.24787987500895 |
| 109 | 73 | `capsule-4180912 | B2 | 0/2 | False | $0.02512 | 399.8` | .0251184;399.771079792059 |
| 110 | 74 | `capsule-4180912 | A2 | 0/2 | False | $0.03480 | 1136.5` | .034799699999999996;1136.4704562909901 |
| 111 | 75 | `capsule-1175539 | B2 | 1/1 | True | $0.01439 | 37.2` | .014386949999999999;37.234022290911525 |
| 112 | 76 | `capsule-1175539 | A2 | 1/1 | True | $0.01160 | 41.6` | .01159875;41.59360274998471 |
| 113 | 77 | `capsule-0921079 | B2 | 1/1 | True | $0.01137 | 70.2` | .011366999999999999;70.23513329203706 |
| 114 | 78 | `capsule-0921079 | A2 | 1/1 | True | $0.01033 | 69.1` | .01033215;69.07418408291414 |
| 115 | 79 | `capsule-1624349 | B2 | 2/2 | True | $0.02214 | 67.5` | .022139850000000003;67.52922300004866 |
| 116 | 80 | `capsule-1624349 | A2 | 2/2 | True | $0.01422 | 96.8` | .014217;96.7821586249629 |
| 117 | 81 | `capsule-9054015 | B2 | 2/2 | True | $0.04354 | 112.7` | .0435351;112.72476250003092 |
| 118 | 82 | `capsule-9054015 | A2 | 2/2 | True | $0.03749 | 160.9` | .03749279999999999;160.87389641697519 |
| 119 | 83 | `capsule-7716865 | B2 | 1/1 | True | $0.03963 | 58.6` | .0396345;58.60444800008554 |
| 120 | 84 | `capsule-7716865 | A2 | 1/1 | True | $0.04790 | 85.9` | .047904;85.87367325008381 |
| 121 | 85 | `capsule-0504157 | B2 | 0/1 | False | $0.03875 | 71.0` | .0387504;71.03394991706591 |
| 122 | 86 | `capsule-0504157 | A2 | 1/1 | True | $0.02827 | 50.4` | .028273799999999998;50.381398375029676 |
| 123 | 87 | `capsule-8807709 | B2 | 2/2 | True | $0.01191 | 26.8` | .0119094;26.810557500110008 |
| 124 | 88 | `capsule-8807709 | A2 | 2/2 | True | $0.01366 | 35.0` | .013658400000000001;35.03408341703471 |
| 125 | 89 | `capsule-2804717 | B2 | 0/2 | False | $0.03498 | 260.1` | .03497970000000001;260.10235949989874 |
| 126 | 90 | `capsule-2804717 | A2 | 1/2 | False | $0.03161 | 420.3` | .0316143;420.33848666597623 |
| 127 | 91 | `capsule-3849634 | B2 | 1/1 | True | $0.02288 | 37.7` | .022882800000000002;37.65871650003828 |
| 128 | 92 | `capsule-3849634 | A2 | 1/1 | True | $0.02916 | 48.2` | .02915685;48.17579912499059 |
| 129 | 93 | `capsule-1724988 | B2 | 2/2 | True | $0.03136 | 90.1` | .03136395;90.14603762491606 |
| 130 | 94 | `capsule-1724988 | A2 | 2/2 | True | $0.02914 | 80.4` | .02914035;80.40677316696383 |
| 131 | 95 | `capsule-9052293 | B2 | 1/1 | True | $0.00433 | 21.0` | .0043284;21.025995584088378 |
| 132 | 96 | `capsule-9052293 | A2 | 1/1 | True | $0.00342 | 13.4` | .003417;13.404061874956824 |
| 133 | 97 | `capsule-2708693 | B2 | 0/2 | False | $0.05285 | 173.4` | .05285430000000001;173.43619666609447 |
| 134 | 98 | `capsule-2708693 | A2 | 1/2 | False | $0.03595 | 65.3` | .0359526;65.26911008299794 |
| 135 | 99 | `capsule-4671827 | B2 | 1/1 | True | $0.04138 | 93.3` | .0413766;93.25897445797455 |
| 136 | 100 | `capsule-4671827 | A2 | 1/1 | True | $0.01538 | 78.9` | .0153795;78.87289183295798 |
| 137 | 101 | `capsule-3262218 | B2 | 0/1 | False | $0.04048 | 72.2` | .04047765;72.17486279108562 |
| 138 | 102 | `capsule-3262218 | A2 | 1/1 | True | $0.03053 | 74.0` | .0305268;74.03735308302566 |

For the version-comparison table below, five-value vectors are ordered **v2,v3,v4,v5,v6**.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 139 | Comparison:7 | `Answer solved / 60 | 20 | 1 | 46 | 46 | 44` | [20,1,46,46,44]/60 | C[2–6]; R2–R6 | Same solved counts;60 selected records each | exact_match | Recomputed from run evaluations. |
| 140 | Comparison:8 | `A solved / 30 | 11 | 0 | 25 | 20 | 24` | [11,0,25,20,24]/30 | R2–R6 | Same;30 A records each | exact_match | — |
| 141 | Comparison:9 | `B solved / 30 | 9 | 1 | 21 | 26 | 20` | [9,1,21,26,20]/30 | R2–R6 | Same;30 B records each | exact_match | — |
| 142 | Comparison:10 | `Retained attempts | 60 | 60 | 61 | 60 | 60` | [60,60,61,60,60] | R2–R3 `runs`;R4–R6 `all_attempts` | [60,60,61,60,60] | exact_match | v4’s additional infrastructure attempt is retained. |
| 143 | Comparison:11 | `Infrastructure failures | 1 | 59 | 1 | 0 | 0` | [1,59,1,0,0] | C; R2–R6 | [1,59,1,0,0] | exact_match | Historical v2/v3 errors corroborate counts despite lacking the later infrastructure flag. |
| 144 | Comparison:12 | `Original hashes unchanged / changed / missing | 59 / 0 / 1 | 60 / 0 / 0 | 58 / 2 / 1 | 60 / 0 / 0 | 59 / 1 / 0` | Listed triples | C `source_audits` | [(59,0,1),(60,0,0),(58,2,1),(60,0,0),(59,1,0)] | exact_match | Absent histogram categories are zero;v4 denominator61. |
| 145 | Comparison:13 | `Old byte-bound stops | 39 | 0 | 0 | 0 | 0` | [39,0,0,0,0] | C `legacy_context_stops`;R2 errors | [39,0,0,0,0] | exact_match | — |
| 146 | Comparison:14 | `Native-count failures | 0 | 59 | 0 | 0 | 0` | [0,59,0,0,0] | C `terminal_count_failures`;R3 errors | [0,59,0,0,0] | exact_match | — |
| 147 | Comparison:15 | `20-call stops | 0 | 0 | 8 | 4 | 3` | Cap20;counts[0,0,8,4,3] | K; C; R2–R6 | Cap20;maximum-call errors[0,0,8,4,3] | exact_match | — |
| 148 | Comparison:16 | `Generations | 423 | 39 | 721 | 664 | 694` | [423,39,721,664,694] | C `model_calls`;run sums | [423,39,721,664,694] | exact_match | — |
| 149 | Comparison:17 | `Sample minutes | 75.67 | 23.69 | 143.07 | 130.39 | 133.87` | Displayed minute vector | C `recorded_sample_seconds_sum` | Seconds[4540.3993059150525,1421.2032271630596,8584.002754332963,7823.136224582151,8032.192970831296] | rounding_ok | Divide by60 and round to two decimals. |
| 150 | Comparison:18 | `Calendar minutes | 76.93 | 57.03 | 147.75 | 134.55 | 138.03` | Displayed minute vector | C `calendar_interval_seconds` | Seconds[4616,3422,8865,8073,8282] | rounding_ok | Divide by60 and round to two decimals. |
| 151 | Comparison:19 | `Estimated model cost USD | 0.7555 | 0.05651 | 1.84094 | 1.50081 | 1.64149` | Displayed cost vector | C;run cost sums | [.7554984,.056513400000000005,1.840941,1.5008088,1.6414878] | rounding_ok | Standard rounding to each displayed precision. |

The next table covers the A/B outcome tables. Two-value vectors are ordered **A,B**. Where Lessons displays `/30`, both raw arm denominators are30.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 152 | Comparison:25;Lessons:12;AB:12 | `answer_solved | 24 | 20`; `Answer solved | 24/30 | 20/30` | [24,20],denominators[30,30] | F `groups`;R6 | [24,20];[30,30] | exact_match | — |
| 153 | Comparison:26;Lessons:13 | `typed_submissions | 26 | 29`; `Strictly typed submissions | 26/30 | 29/30` | [26,29] | F `typed_submissions`;R6 fidelity flags | [26,29] | exact_match | — |
| 154 | Comparison:27;Lessons:14 | `type_noncompliant_submissions | 2 | 0`; `Accepted type violations | 2 | 0` | [2,0] | F `type_noncompliant_submissions` | [2,0] | exact_match | — |
| 155 | Comparison:28;Lessons:15 | `missing_submissions | 2 | 1`; `Missing reports | 2 | 1` | [2,1] | F;E submission flags | [2,1] | exact_match | — |
| 156 | Comparison:29 | `null_answers | 0 | 11` | [0,11] | F `null_answers` | [0,11] | exact_match | Question-level nulls, not null-containing runs. |
| 157 | Comparison:30;Lessons:16 | `runs_with_nulls | 0 | 8`; `Runs containing nulls | 0 | 8` | [0,8] | F `runs_with_nulls`;R6 | [0,8] | exact_match | — |
| 158 | Comparison:31;Lessons:17 | `solved_and_verified_execution | 0 | 20`; `Solved + verified original execution | 0/30 | 20/30` | [0,20] | F `solved_and_verified_execution` | [0,20] | exact_match | Instrumented intersection; not a measured universal fidelity ranking. |
| 159 | Comparison:32;Lessons:18 | `call_cap_failures | 2 | 1`; `Call-cap failures | 2 | 1` | [2,1] | F;R6 errors | [2,1] | exact_match | — |
| 160 | Comparison:33 | `model_calls | 347 | 347` | [347,347] | F;R6 call sums | [347,347] | exact_match | — |
| 161 | Comparison:34 | `sample_seconds | 4896.230562124867 | 3135.9624087064294` | Listed seconds | F `sample_seconds` | [4896.230562124867,3135.9624087064294] | exact_match | — |
| 162 | Comparison:35 | `estimated_cost_usd | 0.78367635 | 0.85781145` | Listed costs | F `estimated_cost_usd` | [.78367635,.85781145] | exact_match | — |

The following claims cover the comparison prose and the repeated semantic-review passages in Comparison and Lessons.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 163 | Comparison:3 | “V3 remains infrastructure-invalid; its score/time are not scientific or efficiency evidence.” | v3 excluded from efficacy/efficiency inference | C[3];R3 | 59 infrastructure/native-count failures among60 attempts | exact_match | — |
| 164 | Comparison:41 | “Application operations including preflights: 1508, failed: 0.” | 1508;0 | None supplied | No operation/preflight ledger or aggregate | missing_evidence | Zero infrastructure failures does not establish zero failed application operations. |
| 165 | Comparison:41 | “Native input counts match on 694/694 generations.” | 694/694 | C[6] | `native_counts_matching_usage=694`;`model_calls=694` | exact_match | — |
| 166 | Comparison:41 | “Rejected controlled operations/submissions: 4.” | 4 | F `rejected_operations` | Four entries, all submission refusals | exact_match | — |
| 167 | Comparison:45 | “Cross-version A movement reflects different trajectories and sampling/time effects, not a treatment delivered to A.” | Attribution to trajectory/sampling/time effects | B;S;D;K | Different visible trajectories;baseline parity true;A lessons null | ambiguous_mapping | No B treatment to A is supported. Sampling/time contributions were not causally estimated. |
| 168 | Comparison:57–59;Lessons:73–75 | “inspected each accepted B question citation and all thirty A visible command sequences”; “assistant-assisted, not independent human agreement or a complete audit of scientific validity”; “does not change scores” | All cited B questions;30 A trajectories;limited review scope | S | 44 B question records, including2 missing placeholders;30 A reviews;explicit matching scope | exact_match | Match is to the supplied review record, not a new independent semantic audit. |
| 169 | Comparison:63;Lessons:79 | `abstained | 11` | 11 | S `B_status_counts`,review recount | 11 | exact_match | — |
| 170 | Comparison:64;Lessons:80 | `supported_within_visible_evidence | 27` | 27 | S `B_status_counts`,review recount | 27 | exact_match | — |
| 171 | Comparison:65;Lessons:81 | `unsupported_or_contradicted | 4` | 4 | S `B_status_counts`,review recount | 4 | exact_match | — |
| 172 | Comparison:66;Lessons:82 | `no_submission | 2` | 2 | S `B_status_counts`,review recount | 2 | exact_match | Counts169–172 sum to44 question records. |
| 173 | Comparison:70–71;Lessons:86–87 | “These question counts have a different denominator from the thirty run-level successes.” | Thirty run-level successes | F `groups.B`;R6;S | B runs30;B successes20;A successes24;B question records44 | number_mismatch | Replace **“thirty run-level successes”** with **“thirty B runs.”** |
| 174 | Comparison:68;Lessons:84 | “`capsule-1175539` repeat 2, scores correctly with SCZ but cites an adjusted regression coefficient instead of group medians” | Correct score;unsupported citation | S matching B question;R6 | SubmittedSCZ;unsupported status;adjusted GLM coefficient;solved=true | exact_match | — |
| 175 | Comparison:76–79;Lessons:92–95;AB:24 | “selects 0.77 from the Original section rather than 1.31 from Recalculated”; “Type and provenance checks both pass; semantic support fails.” | 0.77 vs1.31;mechanical checks pass;semantic failure | S capsule-7716865 B1;F;R6 | Submitted.77;review identifies1.31;unsupported;type/provenance true;unsolved | exact_match | — |
| 176 | Comparison:79–81;Lessons:95–97 | “uses the generated information-gain table for a figure question; the feature name is supported, but visual-method compliance is not certified” | Table content support without visual-method certification | S capsule-1624349 B1 q2 | `RAWRED-MEAN`;supported;explicit table-versus-figure caveat | exact_match | — |
| 177 | Comparison:83;Lessons:99;AB:20 | “`render_appendix()` fails because extracted execution lacks the active R Markdown context. The controller rejects the count from that failed execution and accepts null.” | Partial output rejected after execution failure | S capsule-3262218 B2;F rejected operations | Computed45 rejected for failed-execution provenance;finalnull;rendering-context failure | exact_match | — |
| 178 | Comparison:83;Lessons:99 | “`capsule-2708693` repeat 2 successfully executes all chunks but reaches the call cap without a report”; “unverified status reflects the missing validated submission” | Successful execution;cap;missing report | E;S;R6 matching B2 | Successful original executions1;calls20;submissionfalse;unverified | exact_match | — |
| 179 | Comparison:85–86;Lessons:101–102 | “B `capsule-4671827` repeat 1 selects the correct generated Semantic-based/Label-based plot; A cites a different Greedy/Combination source cell.” | Correct B plot versus wrong A source selection | S matching B and A reviews | B supported Semantic-based plot;A wrong Greedy/Combination source inference | exact_match | — |
| 180 | Comparison:87–88;Lessons:103–104 | “original-chunk table headers resolve k=21 versus n=620”; “not causal effect estimates” | k21;n620;descriptive mechanism | S capsule-2708693 B1 q2 | Finding gives k21,n620;submitted620;manual observational scope | exact_match | — |
| 181 | Comparison:90;Lessons:106;AB:28 | “59 unchanged, 1 changed”; “regenerates six inventoried processed RDS files”; “the automatic `violated` status is retained” | 59;1;six changed inputs;one violated run | C[6];S capsule-3262218 B2;F;E | unchanged59;changed1;review specifies six RDS inputs;violated1;original dispatch true | exact_match | Six-file detail matches the supplied review; underlying per-file hash pairs are not supplied. |
| 182 | Comparison:97;Lessons:113;AB:22 | “explicit additional/reimplemented scientific calculations in 14/30 trajectories”; “not a measured overall fidelity failure rate” | 14/30;narrow observation | S | 30 A reviews;14 true reimplementation flags;explicit scope limitation | exact_match | Independently recounted. |
| 183 | Comparison:99;Lessons:115 | “`{'both_failure': 4, 'both_success': 18, 'regression': 2, 'gain': 6}`” | 4;18;2;6 | R5;R6 paired by A task/repeat | Exactly4,18,2,6 | exact_match | 18+2=20 v5 successes;18+6=24 v6 successes;total30. |
| 184 | Comparison:71–74,92–95;Lessons:87–90,108–111 | “Null and missing answers do not count as supported”; “neither successful reproductions nor silently retried infrastructure cells” | Null/missing excluded from support;scientific blockers retained | S;R6;Z6 retry policy | Null11 and missing2 separate from supported27;blocked runs unsolved;zero v6 infrastructure retries | exact_match | Supports the limited evidence interpretation and retained scientific failures. |

The remaining AB interpretation claims follow.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 185 | AB:7 | `Model, tasks, resources and request budget | Same | Same` | Same A/B model/tasks/resources/budget | R6;Z6;K | Same model and fifteen task IDs;one frozen pilot config with20 calls,1800sec,$1 budget | ambiguous_mapping | Model/task equality is directly verified. Full effective per-run resource/budget configuration is not included in summaries. |
| 186 | AB:8–9 | “Unrestricted shell; can write calculations”; “Controller dispatch of hash-verified original author files”; “Must trace to a successful original execution” | Different tools;B successful-output provenance | E;F;S | All30 B dispatches match;29 submitted B reports provenance true;A authored calculations observed | exact_match | Matches supplied execution audit and observed trajectories. |
| 187 | AB:10 | `Numeric types | Measured after submission | Enforced before acceptance` | Different validation timing | F;E | A violations2;B violations0;B typed29 | ambiguous_mapping | Observed compliance matches; exact validation timing is not independently established from these summaries. |
| 188 | AB:11,20 | “May infer or recalculate”; “May abstain with null; source-only answers rejected”; “B fails to choose an allowed standalone script or the available chunk fallback” | A inference;B null/rejection and workflow-choice limitations | F;S | Eight B null-containing reports;four provenance refusals;A inference/recalculation and B workflow omissions described | exact_match | — |
| 189 | AB:14 | “No B lessons were supplied to A.” | A no B lessons | K;Z6;D | A `lessons=null`;exact-baseline protocol;parity check true | exact_match | Verified against frozen baseline configuration, not every request prompt. |
| 190 | AB:16–18 | “Among thirty matched task/repeat pairs, five are A-only successes and one is B-only, producing a net difference of four.” | 30 pairs;5 A-only;1 B-only;net4 | P6;R6 | Pairs30;A_only5;B_only1;5−1=4=24−20 | exact_match | Also verifies “The observed four-run gap.” |
| 191 | AB:18 | “B's ten unsuccessful runs comprise **eight reports containing nulls, one call-cap failure without a report, and one incorrect non-null report**. A has four incorrect reports and two call-cap failures without reports.” | B10=8+1+1;A6=4+2;infra0 | R6;F;E | Exactly those mutually exclusive partitions;infrastructure_attempts[] | exact_match | All failures retained in the60-cell denominator. |
| 192 | AB:24 | “Two score-successful runs cite adjusted regression coefficients or means to answer median questions; the separate artifact review marks these citations unsupported.” | Two solved runs with unsupported median evidence | S;R6 | capsule-1175539 B2:one unsupported citation;capsule-1724988 B2:two;both runs solved | exact_match | Two runs contain three unsupported question citations. |
| 193 | AB:28 | “All thirty B executed command sequences match the original-file dispatcher”; “All accepted B reports comply with the numeric contracts.” | Dispatch30/30;accepted compliance29/29 | E;F | Thirty B dispatch-match flags true;29 submissions,all type-compliant | exact_match | Every B record has at least one original-execution attempt. |
| 194 | AB:30 | “The mechanical score-plus-verified-execution intersection is 20/30, but semantic evidence review is separate.” | Joint20/30;separate semantics | F;S | B joint20,runs30;independent question-level statuses | exact_match | — |
| 195 | AB:3,30 | “a **combined lessons-and-capabilities intervention**, not a clean estimate of the effect of lesson text”; “The observed score gap cannot isolate a causal effect of lessons” | No isolated lesson-text causal effect | Z6;R6 | Combined capabilities/type/provenance intervention;no lesson-only contrast | exact_match | No seed-specific causal estimate is asserted. |

The remaining Lessons claims follow; its repeated outcome and semantic-review claims are recorded above.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 196 | Lessons:5 | “V5's B 26/30 included scientific reimplementations.” | 26/30;some v5 B reimplementation | R5;supplied reviews | B1 solved12+B2 solved14=26/30;no supplied v5 B command review | missing_evidence | The score is exact. The reimplementation component is not established by v6 semantic reviews or the v4→v5 A-only decline review. |
| 197 | Lessons:28–33 | “all original inputs are hashed before execution”; “execute whole original notebooks or extract all R Markdown chunks using knitr”; “do not accept model-authored scientific fragments” | Universal pre-execution hashing;wrapper implementation restrictions | E;S;Z6 | Observed original-file dispatch;wrapper examples and rendering-context failure;host inventory | ambiguous_mapping | Full pre-execution input ledgers, wrapper source, and tool schemas are absent. Actual trajectory evidence does not fully establish the universal implementation wording. |
| 198 | Lessons:35–37,56–58 | “rejects wrong numeric types rather than coercing them”; “The gate was specified before ten new training outcomes”; “at least two verified B successes” | Rejection-not-coercion;prespecified gate≥2 | D;E;F | Gate passed;unchanged=false flag for changes;ten scientific outcomes;29 compliant B submissions | missing_evidence | The original gate threshold/timestamp and specific type-rejection-versus-coercion evidence are not supplied. |
| 199 | Lessons:46–48 | “All seven changed A pairs”; “v4 25/30 to v5 20/30”; “six regressions, one gain, nineteen successes in both and four failures in both” | 7;25→20;6;1;19;4 | B;R4;R5 | Exactly those counts | exact_match | 19+6=25;19+1=20;6+1=7;all categories sum30. |
| 200 | Lessons:48–52 | “Several regressions already had adequate output but selected the wrong quantity or never submitted. Others rewrote scientific calculations. The same A prompt/tools/configuration were used” | Descriptive mechanisms;v4/v5 A parity | B;Z4;Z5;D | Matching mechanisms;identical agent/scorer/pilot hashes for v4/v5;v5/v6 parity boolean true | exact_match | Underlying prompt/schema comparison is subject to claim17’s evidence limitation. |
| 201 | Lessons:56–61 | “ten new training outcomes”; “B achieved three. A scored four”; “One infrastructure setup failure and an initial synthetic plotting-probe failure remain retained”; “The fixture was fixed without changing the scientific candidate. No acceptance threshold changed.” | 10;B3;A4;setup1;initial probe1;candidate/gate unchanged | D;eleven development summaries | Scientific10;B verified3;A solved4;setupfailure1;initial probe retained;fixture-only correction;gate_changed_after_results=false | exact_match | Does not establish the separate claim that the original gate was prespecified. |
| 202 | Lessons:63–66;Comparison:45 | “All fifteen formal tasks were exposed before this revision”; “All failures remain final”; “Scientific failures are final; infrastructure attempts never satisfy a cell.” | Fifteen exposed;final scientific failures;infrastructure excluded | Z6;R6 | Fifteen previous IDs;completion policy first non-infrastructure outcome;scientific failures never retried;60 attempts=60 outcomes | exact_match | Appropriately limits generalization and significance claims. |

The delivery-specific claims complete the ledger. The repeated video-duration and GitHub Actions claims are recorded in claims1 and3.

| claim_id | location | paper_text | paper_value | evidence_file | evidence_value | status | details |
|---:|---|---|---|---|---|---|---|
| 203 | Delivery:17–19 | “checked in a signed-out browser: playback works, it is Unlisted”; “The authorized cloned narration represents the author's own voice.” | Video access/status and narration attribution | None supplied | No video/browser/narration verification record | missing_evidence | The supplied numerical acceptance reports do not establish these claims. |
| 204 | Delivery:23–25 | “The retained acceptance run executed original code, produced three candidate answers, and preserved evidence and an input-integrity audit.” | Original execution;three answers;preserved integrity audit | O;KP | Diabetes task;questions3;completed;browser passed;author_only policy | ambiguous_mapping | Three questions are recorded. Actual candidate answers, dispatch record, and input-integrity findings for this run are not supplied. |
| 205 | Delivery:26 | “MSE 2548.07 in the actual stdout” | MSE2548.07 | None supplied | No MSE/stdout value in the allowed records | missing_evidence | The diabetes run’s stdout is outside the supplied evidence. |
| 206 | Delivery:26–27 | “assistant-attributed reviews and review history”; “a report with working offline citations” | Assistant reviews/history;offline export navigation | O;X;W | O reviews_saved3,reviewer_kind assistant;X reviewed_questions3,assistant,offline navigation passed;W review/export passed | ambiguous_mapping | Reviews and offline navigation are supported. The walkthrough/history display is not, and X is a different export record from O. |
| 207 | Delivery:28–29 | “five model calls, took 20.4015 seconds, and had an estimated model cost of $0.00422805” | 5;20.4015;$0.00422805 | O `run` | 5;20.40147587505635;.00422805 | rounding_ok | Calls and cost exact;seconds round to four decimals. |
| 208 | Delivery:32–34 | “bounded product acceptance results, not proof of paper-wide reproduction, independent human validation, or a consistent benefit from lessons”; “Historical A/B studies, earlier versions, failed attempts and source evidence are preserved.” | Bounded acceptance;retained history | O;W;R1–R6;I;S | Product acceptance;independent researcher evaluation not performed;formal/historical failures retained | exact_match | Preservation is verified for the supplied records, not every referenced artifact byte. |
| 209 | Delivery:38–39;README:7,13 | “the working development-host application, its public read-only evidence archive, source repository, documentation and narrated video”; “The website is a read-only evidence archive” | Delivered/public component scope | O;W;V | Development workflow passed;public execution pending;offline navigation validation passed | ambiguous_mapping | Development acceptance is supported. Complete public availability, video delivery, and website behavior are not directly established by these files. |
| 210 | Delivery:40–43 | “prepared-project upload, execution, evidence review and export on the development host”; “Durable public execution hosting and independent researcher evaluation remain future work” | Development workflow;public execution/evaluation pending | O;W;X | Authenticated workflow passed;review/export passed;pending_server_access;external user acceptance not performed | exact_match | The separate GitHub Pages architectural limitation is not a live hosting test. |
| 211 | Delivery:45–47 | “No always-on local server is needed”; “they remain outside Git” | Remote access independence;private material excluded from Git | None supplied | No hosting dependency or relevant Git-inventory evidence | missing_evidence | Cannot establish these assertions from run/acceptance JSON. |
| 212 | Delivery:53–55 | “the video under Project Video 1 and an empty Project Final (Video)” | Course-sheet occupancy | None supplied | No course-sheet snapshot | missing_evidence | Course column identifiers are labels, not experimental measurements. |
| 213 | Delivery:57–58 | “ready for a first-delivery review within the scope above. Course acceptance and any required interim submissions remain the instructor's decision.” | Bounded readiness;no course-acceptance claim | O;W;V | Product validations passed;no instructor acceptance record | exact_match | Readiness is an evaluative conclusion; the text does not assert instructor acceptance. |

The necessary factual corrections are the two **“thirty run-level successes”** occurrences and the README’s **same-tools** description. The development-only wording needs an explicit historical qualification. The other flagged claims need the missing evidence or narrower wording before the paper can receive a strict paper-to-evidence PASS.
