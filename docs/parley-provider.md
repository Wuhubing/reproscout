# MIT Parley provider and the opt-in conservative token estimate

The intended-host GitHub Actions acceptance run uses an MIT Parley key
(`https://parley.api.mit.edu/v1`) instead of an OpenAI key. Parley is
OpenAI-compatible: it serves `gpt-5.4-mini-2026-03-17` through `POST /v1/responses`
(verified 2026-11-29). The model id stays `openai/gpt-5.4-mini-2026-03-17`. Inspect's
OpenAI provider reads `OPENAI_BASE_URL`; see `model_base_url(..., "OPENAI_BASE_URL")` in
Inspect 0.3.290. When a custom base URL is set, Inspect also disables explicit
prompt-cache hints.

## Why a fallback exists

Before every model call, ReproScout counts the complete Responses request (input,
tools and reasoning) with `responses.input_tokens.count`. It then reserves the budget
against that count. Parley does **not** implement `POST /v1/responses/input_tokens`
(it returns `404 Cannot POST`), so in native mode every run against Parley fails
before the first generation. This was re-checked live on 2026-11-29 and is still true:
native mode raises `NotFoundError 404`.

## It is opt-in only

```
REPROSCOUT_REQUEST_COUNTING=local_conservative_estimate
```

- If the variable is unset or empty, ReproScout uses native counting
  (`native_full_responses_request`). That path is unchanged: there is no fallback, and
  an endpoint failure still refuses generation.
- Any other value fails loudly with `Unknown REPROSCOUT_REQUEST_COUNTING`. The check
  runs before a run directory is created.
- In estimate mode, the run's `config.json` records
  `"request_counting": "local_conservative_estimate"`. Every request check and settled
  call in `budget.json` records `count_method: "local_conservative_estimate"`, the
  encoding, the multiplier, the margin and the per-image bound. Settled calls also record
  `estimate_minus_actual_input_tokens` and `estimate_to_actual_ratio`.

## The estimate

`src/reproscout/request_count.py::conservative_estimate` works on the same `wire`
request that native counting would send:

1. Inline `data:image/...` payloads are removed. Each image is charged a fixed bound of
   **3000 tokens**. `view_image` thumbnails images to at most 1024×1024, and the bound
   covers both patch-based billing (≤1536 patches × 1.62 = 2489) and tile-based
   billing (≤85 + 170×16 = 2805). Other inline media, file inputs and audio inputs are
   refused because they cannot be bounded.
2. The canonical JSON (`sort_keys=True`) is tokenized with tiktoken `o200k_base`.
3. estimate = ceil(raw × **1.25**) + **512** + images × 3000.

The budget then adds its existing `token_count_margin` (2048) on top, as it does in
native mode. After each call, the existing reconciliation compares the estimate with
the provider's `usage`. If actual input exceeds the bound, the run stops.

`o200k_base` is loaded by tiktoken, which inspect-ai already depends on. On first use
tiktoken downloads the encoding file from `openaipublic.blob.core.windows.net`, unless
it is already in `TIKTOKEN_CACHE_DIR`. If that download fails, the count fails and
generation is refused. Nothing falls back silently.

## Measured over-estimate ratios (Parley, 2026-11-29)

These are real `/responses` calls made through ReproScout's own `bounded_generate`
(count → reserve → generate → settle) with the project's actual tool schemas. Reproduce
them with `scripts/measure_count_estimate.py`. The raw data are in
`audits/parley-count-estimate.json`.

| Request | Tools | Raw o200k | Estimate | Actual `usage.input_tokens` | Estimate / actual |
|---|---|---:|---:|---:|---:|
| System + task, turn 1 | base (4) | 792 | 1502 | 592 | 2.54 |
| Turn 2 with tool call + code result | base (4) | 1319 | 2161 | 991 | 2.18 |
| CJK/Spanish + 120 decimals | base (4) | 1387 | 2246 | 1189 | 1.89 |
| One 768×768 PNG, short text | none | 98 | 3635 | 705 | 5.16 |
| System + task, turn 1 | controlled (6) | 1123 | 1916 | 793 | 2.42 |
| Turn 2 with tool call + code result | controlled (6) | 1662 | 2590 | 1189 | 2.18 |

The estimate was at or above actual usage in every sample (minimum 1.89×). Even without
the multiplier and margin, the raw JSON token count was already ≥1.16× actual in every
text sample. The tests in `tests/test_request_count_estimate.py` replay these recorded
samples. No sample reported cached tokens: `input_tokens_cache_read` and
`input_tokens_cache_write` were `None`, which `budget.py` treats as 0.

The cost of over-reserving is that each call reserves roughly 2× its real input. With
the 60k-token context cap and the default $1 budget, this matters only in very long
runs.

## Pricing caveat

Budget pricing uses OpenAI list prices for gpt-5.4-mini (`configs/pilot.json`:
$0.75 / $0.075 cached / $4.50 per million input / cached input / output tokens). We could
not verify Parley's billing because its documentation requires an MIT login. **All cost
figures for Parley runs are estimates at OpenAI list price and may differ from what
Parley actually charges.** No Parley-specific prices are assumed. The six measurement
calls above cost about $0.0049 at OpenAI list price.

## Historical experiments

All frozen experiments and reports under `experiments/**` and `reports/` used native
`responses.input_tokens.count` against the OpenAI API (`request_counting:
native_full_responses_request`). The estimate mode does not change or reinterpret them.
