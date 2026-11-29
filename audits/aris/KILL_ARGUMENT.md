# Kill Argument Report: ReproScout

**Date**: 2026-11-29
**Skill**: ARIS `/kill-argument` (layer 5 of the audit chain)
**Reviewer model**: Codex MCP, requested model `gpt-6-astra`, reasoning `ultra`. Two fresh read-only threads were used, with no `codex-reply`.
**Attack thread**: `01a229a4-b583-71d0-b10f-e1e813376352`
**Adjudicator thread**: `01a229a6-92be-7b30-a974-e38ad163460b`
**Verdict**: **FAIL** (`reason_code: unresolved_critical`). The skill computed this from the per-point counts. The adjudicator did not grade itself.

*Adaptation:* the hostile persona was changed from a NeurIPS reviewer to a reviewer for a software-systems or research-tools project, because ReproScout's "paper" is its repository documentation. It contains scope claims but no theorems.

## Net assessment

> The project does not defeat the attack against evidentiary support for researcher assistance. It documents functioning execution and review facilities, explicitly separates scoring from scientific support, and supplies concrete review aids. Those responses mitigate overinterpretation but leave the headline's practical benefit unevaluated. A senior reviewer could accept the bounded software contribution while sustaining rejection of an empirically established researcher-assistance contribution.

## Attack memo (verbatim)

> Reject on the central evidentiary gap: ReproScout's headline promises assistance to researchers, yet its evaluation assumes the expert work that determines whether that assistance is useful (README.md:3). Before execution, users must supply explicit questions, answer types, a prepared archive, an original-input inventory, hashes, and a pinned container image (docs/product-guide.md:7). After execution, they must determine whether the cited computation actually answers the scientific question (docs/product-guide.md:9). These are substantive prerequisites and unresolved interpretive obligations. The repository itself records a correctly scored answer citing a regression coefficient where the question required group medians, demonstrating that successful execution and accepted answers can leave the decisive review task unfinished (docs/lessons-analysis.md:84). The resulting research obligation is therefore to show that intended users can prepare projects and reach reliable judgments with this workflow, and to measure the effort and errors involved. The showcased product acceptance instead runs a prepared scikit-learn diabetes example and demonstrates navigation, attributed reviews, and export (docs/first-delivery.md:23); independent researcher evaluation remains unperformed (docs/first-delivery.md:42). This establishes operability after expert preparation. It leaves the claimed researcher assistance unevaluated at both ends of the workflow, precisely where scientific judgment and adoption costs reside.

## Adjudication (per point)

| Point | Label | Verdict | Severity |
|---|---|---|---|
| P_1 | Expert preparation is assumed | partially_answered (an intentional scope choice that holds up for tooling aimed at prepared projects) | major |
| P_2 | Accepted answers do not establish scientific support | partially_answered (keeping a human in the judgment is intentional and holds up, but reliability is not shown) | major |
| P_3 | Independent researcher performance remains untested | **still_unresolved** | **critical** |
| P_4 | Human effort and error costs are unmeasured | **still_unresolved** | major |

- **P_1:** `docs/product-guide.md:7` confirms the prerequisites. ZIP import validates them (`new-project-walkthrough-v9.md:21`), but provisioning the image is outside the import step (`:15`).
  *Fix:* have intended users prepare unfamiliar releases, and report completion rate, errors, time, and how much help they needed.
- **P_2:** `lessons-analysis.md:84` records the case where a coefficient was submitted for a question about medians. The workflow does require semantic review (`product-guide.md:9`, `workspace-guide-v8.md:42`).
  *Fix:* test whether users catch planted mismatches such as coefficient-vs-median, and compare their decisions against expert adjudication.
- **P_3:** the acceptance runs were led by the assistant (`online-pilot-v10.md:70`). Independent evaluation is listed as future work (`first-delivery.md:42`).
  *Fix:* run an independent study with target users, from preparation through the final judgment.
- **P_4:** `results.md:9` and `:21` report only model and execution cost.
  *Fix:* report human time spent on preparation and review, interventions, abandoned attempts, and false-support and false-rejection decisions.

**Summary:** 4 points. 0 answered, 2 partially answered, 2 still unresolved.

## Top action items
1. Complete an independent researcher study that runs from preparing an unfamiliar project through the final judgment, with a comparison workflow.
2. Measure total human effort and judgment errors, including misleading evidence, failures, and the help participants received.
3. State prominently that researcher benefit is an intended use that has not been tested. Name prepared-project execution and evidence management as the demonstrated contribution.

## Recommendation
- P_3 and P_4 are **research-level** gaps. They cannot be closed in 4 days at full scale. A small formative study is feasible in that time: 1–2 researchers and 4–6 reports, which is what John asked for. Report it honestly as formative, not as a usability claim.
- Item 3 is **writing-level**. Fix the headline and the video narration now.
