# New-project demo: hand-written digits SVC (scikit-learn 1.0.2)

A fresh import example, built with `scripts/make_project_bundle.py`, that is not one of the
earlier examples. Import `sklearn-digits-svc-102.zip` from **Projects → Import** in the app.

## Provenance

- Upstream: <https://github.com/scikit-learn/scikit-learn/blob/7e1e6d09bcc2eaeba98f7e737aac2ac782f0e5f1/examples/classification/plot_digits_classification.py>
- Commit: `7e1e6d09bcc2eaeba98f7e737aac2ac782f0e5f1` (tag `1.0.2`); author Gael Varoquaux; BSD-3-Clause.
- `code/plot_digits_classification.py` SHA-256: `cc3fccb75dcda4b440ea06b6f9cda9aa0cc72449f3eb8b983956cfdd690abf8f` (3,777 bytes, unchanged).
- `code/LICENSE` is upstream `COPYING` at the same commit, SHA-256 `bc2e5553b31344779335ddadac8de6f9d12da6f4ce46e22a8e2820951a1d5458`.
- `code/README.md` is ReproScout preparation metadata, not upstream code.
- Data: the 8x8 digits dataset packaged with scikit-learn, fixed by the image digest; no network needed.
- Runtime: the same digest-pinned scikit-learn 1.0.2 image as the other import examples (not an image published by the scikit-learn authors).
- Bundle SHA-256: `35dad11da8c2d71ebc31bb762967d7722c671d96d3b33d4c69c51e4aa9d1f298`; prepared archive SHA-256: `506dc4f28ddac61ffd7df73776c97ef3264a0daeb28ffe023dface7eec6bd32b`.

Rebuild and verify: `uv run python scripts/make_project_bundle.py deliverables/new-project-demo --check`.

## Questions

1. What overall accuracy does the original example's classification report print?
2. What macro-average F1-score does the original example's classification report print?
3. What recall does the original example's classification report print for digit 3?

No reference answers were given to the model.

## Verification run (2026-12-01, Mac mini, MIT Parley provider)

Imported through the real `POST /api/projects/import` endpoint of `reproscout serve`, run in a
separate temporary workspace with the normal budget (20 calls, 1,800 s, $1). First attempt.

| Measure | Result |
| --- | --- |
| Run ID | `20261201T135651848221Z-sklearn-digits-svc-102-run-A1` |
| Status | success; `verified_original_execution` |
| Model calls | 5 (`gpt-5.4-mini-2026-03-17`) |
| Estimated cost | $0.0057 (uncached upper bound $0.0066); OpenAI list prices, Parley charges not verified |
| Duration | 17.4 s |
| q1 accuracy | 0.97 — stdout line 15 |
| q2 macro-avg F1 | 0.97 — stdout line 16 |
| q3 recall, digit 3 | 0.87 — stdout line 7 |
| Source audit | 4 of 4 inventoried inputs unchanged |

All three cited lines match the printed classification report (`verification-run/step-003.stdout.txt`).
Evidence copied from the run: `verification-run/`.
