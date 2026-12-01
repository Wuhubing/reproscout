# Final Paper Claim Audit (2026-12-01)

**Skill**: ARIS /paper-claim-audit. Fresh zero-context Codex thread `01a2305f-f06a-70f0-b7ef-f18b4e8ece83`, requested gpt-6-astra, ultra, read-only.
**Paper**: README.md, docs/independent-review-study.md, docs/intended-host-acceptance.md, docs/parley-provider.md at 86a4d2a.

**Verdict: WARN.** 781 claims checked: 651 exact_match, 59 rounding_ok, 0 number_mismatch, 0 aggregation_mismatch, 0 config_mismatch, 0 unsupported_claim, 4 ambiguous_mapping, 61 missing_evidence, 6 scope_overclaim.

- missing_evidence means the claim could not be verified from the deliberately narrow evidence set given to the auditor (video durations, historical commit provenance, external model documentation and so on). It does not mean the claim is false.
- All 6 scope_overclaims were fixed in e59ca5e:
  - Provider reachability (README.md:11, intended-host-acceptance.md:181 and :210, parley-provider.md:4) is now stated as observed per host rather than as an access policy.
  - 'pinned author image' is now 'pinned compatible runtime image', matching the manifest.
  - The budget-denial rule (parley-provider.md:176) is now stated exactly.

Video v4 (narration) was reviewed separately. Its MINOR wording findings were left unchanged by the author's decision; see .aris ledger.
