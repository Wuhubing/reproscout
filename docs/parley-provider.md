# MIT Parley provider and the opt-in local token estimate

The intended-host GitHub Actions acceptance run uses an MIT Parley key
(`https://parley.api.mit.edu/v1`) instead of an OpenAI key. **The retained GitHub-hosted run could
not reach Parley** (run 46333721931 failed its first model call with `APIConnectionError`),
while the MIT-network run succeeded, so the full acceptance run was completed on a
machine inside the MIT network instead; see `docs/intended-host-acceptance.md`.

Scope of that acceptance evidence: the GitHub run on the documented amd64 Linux target did
not complete end to end. The full pass ran once on macOS arm64 (Mac mini) with a Colima `vz`
VM and amd64 containers under QEMU user-mode emulation, which is not the documented
deployment target. It did not test the public hosted service, its reviews are scripted
(`automated`), not human, its blocked example is a synthetic fixture, and it used a fresh
clone but an already-warm uv cache.

Parley is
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
- In estimate mode, the following records name the method:
  - The run's `config.json` records `"request_counting": "local_conservative_estimate"`.
  - Both `summary.json` paths, the success path and the runner-exception path, record
    `request_counting`, a short note on the method and a `pricing_basis` statement.
  - `report.html` shows the same information and links the per-call ledger
    (`budget.json`).
  - Every request check, count failure and settled call in `budget.json` records
    `count_method`. Successful counts also record the encoding, the multiplier, the
    margin, the image allowance and structural counts of any encrypted reasoning items.
  - Settled calls also record `estimate_minus_actual_input_tokens` and
    `estimate_to_actual_ratio`.

  In native mode none of these extra fields appear.

## The estimate, and what it does not guarantee

`src/reproscout/request_count.py::conservative_estimate` works on the same `wire`
request (input, tools, reasoning) that native counting would send:

1. Only typed `input_image` parts inside `input` are treated as images. Their
   `image_url` is removed from the text and replaced by a fixed allowance of **3000
   tokens** each. Every other string is tokenized normally, including message text,
   tool arguments, tool outputs and tool schemas, and text that happens to start with
   `data:`. Actual `input_file` and `input_audio` items are refused.
2. The canonical JSON (`sort_keys=True`) is tokenized with tiktoken `o200k_base`.
3. estimate = ceil(raw × **1.25**) + **512** + images × 3000.

**This is an empirical estimate, not a proven bound.** It was observed to exceed actual
usage only in the specific setting measured below:

- gpt-5.4-mini on MIT Parley;
- ReproScout's base and controlled tool sets;
- the `view_image` path;
- six small requests with 592–1,189 actual input tokens.

Nothing guarantees that it never under-reserves for longer tool histories, other
models, or other providers. If the estimate is too low, ReproScout detects it only
**after** the call settles: `Budget.settle` stops the run when actual input exceeds the
counted bound, but by then that call has already been paid for. The budget's existing
`token_count_margin` (2048) is still added on top, as in native mode.

**Encrypted reasoning is a known limitation.** Encrypted reasoning items from earlier
turns are tokenized as ciphertext. The provider decodes them and charges its own
reasoning-token count, and no upper-bound relationship between the two is proven. None
of the measured samples contained an encrypted reasoning item. The ledger records
`estimate_encrypted_reasoning_items` and `estimate_encrypted_reasoning_chars` for each
request, so that runs where reasoning history is present can be audited afterwards.

**The image allowance is specific to the current `view_image` path.**

- `view_image` thumbnails every image to at most 1024×1024 and sends it at the default
  detail (`auto`).
- The [OpenAI vision guide](https://developers.openai.com/api/docs/guides/images-vision),
  checked 2026-11-29, gives the following for gpt-5.4-mini:
  - 32 px patches;
  - a 2,500-patch budget for `high` and `auto` (the `low` budget is larger);
  - a 1.2 multiplier.
- A 1024×1024 image is therefore at most 32×32 = 1,024 patches × 1.2 = **1,229 tokens**.
  The 3000-token allowance keeps headroom over that.
- The estimator refuses images it cannot place on this path: non-inline images, images
  larger than 1024 px, and any detail level other than `auto`, `low` or `high`.
- The allowance is not a bound for other models, for unrestricted dimensions, or for
  `original` detail.

`o200k_base` is loaded by tiktoken, which inspect-ai already depends on. On first use
tiktoken downloads the encoding file from `openaipublic.blob.core.windows.net`, unless
it is already in `TIKTOKEN_CACHE_DIR`. If that download fails, the count fails and
generation is refused. Nothing falls back silently. To make a failure easy to diagnose,
prewarm the cache on the host before the timed run:

```
uv run python -c 'import tiktoken; tiktoken.get_encoding("o200k_base")'
```

## Inspect's reasoning-summary probe

This is an existing integration limitation, not part of the estimator. When
`reasoning_summary` is unset, Inspect 0.3.290's OpenAI provider sends one extra
`responses.create` capability probe per provider instance (`input="Please say 'hello,
world'"`, `reasoning.summary="auto"`). The probe has no output cap, and its usage is
discarded. ReproScout's native mode leaves `reasoning_summary` unset. Historical
native-count runs may therefore have included one such unmetered probe, outside the
budget ledger and the call limit.

Estimate mode sets `reasoning_summary="none"`. Each generation is then exactly one
capped dispatch, and its `reasoning` object (`{"effort": ...}`) matches the counted
request. `tests/test_request_count_estimate.py` checks this with a mocked dispatch. The
native configuration is deliberately unchanged.

## Measured samples (Parley, 2026-11-29)

These are real `/responses` calls made through ReproScout's own `bounded_generate`
(count → reserve → generate → settle) with the project's actual tool schemas, in
estimate mode. The script counted exactly 6 provider requests, so no probe was sent.
Reproduce them with `scripts/measure_count_estimate.py`. The raw data are in
`audits/parley-count-estimate.json`.

| Request | Tools | Raw o200k | Estimate | Actual input | Estimate / actual |
|---|---|---:|---:|---:|---:|
| System + task, turn 1 | base (4) | 792 | 1502 | 592 | 2.54 |
| Turn 2 with tool call + code result | base (4) | 1364 | 2217 | 1030 | 2.15 |
| CJK/Spanish + 120 decimals | base (4) | 1387 | 2246 | 1189 | 1.89 |
| One 768×768 PNG, short text | none | 98 | 3635 | 705 | 5.16 |
| System + task, turn 1 | controlled (6) | 1123 | 1916 | 793 | 2.42 |
| Turn 2 with tool call + code result | controlled (6) | 1659 | 2586 | 1189 | 2.17 |

- **Ratios:** the minimum estimate/actual ratio was 1.89. In every text sample the raw
  JSON token count alone was already at least 1.16× actual.
- **Cached tokens:** five samples reported no cached input. Controlled turn 2 reported
  1,024 cache-read tokens plus 165 uncached input tokens; the table's actual input is
  their sum, 1,189. No sample reported cache-write tokens (`None`, which `budget.py`
  treats as 0).
- **Encrypted reasoning:** no sample carried an encrypted reasoning item, because the
  first turns produced 0 reasoning tokens.
- **Tests:** `tests/test_request_count_estimate.py` asserts these recorded results. It
  does not rerun the estimator on the saved requests.
- **Earlier round:** an earlier measurement round on the same day ran before the probe
  was suppressed. It likely sent one extra unmetered probe, so that round made about 8
  Parley requests rather than the 7 counted.

## Effect on the CI acceptance budget

The acceptance run allows 10 calls, 300 seconds and $0.10. It inherits a 4,096-token
output cap, a 60,000-token input limit and the 2,048-token margin.

For an estimate E, each call reserves:

  (E + 2048) × $0.75/M + 4096 × $4.50/M = (E + 2048) × $0.00000075 + $0.018432

For the recorded samples that is $0.021–0.023. On settlement the reservation is
replaced by the actual cost, so over-estimation does not accumulate across successful
calls.

- **Cost limit:** a call is denied when the remaining budget is below its full input-plus-output reservation (up to about $0.063 per call at the acceptance limits). Native mode is
  affected too, because both modes reserve the full output cap.
- **Context limit:** text-only requests hit it once the raw JSON reaches about 45,952
  o200k tokens, because ceil(1.25 × raw) + 512 + 2048 must be ≤ 60,000.

The retained historical completed-example run
([`reports/actions-runs/20261119T060422381488Z-sklearn-diabetes-ols-102-run-A1/`](../reports/actions-runs/20261119T060422381488Z-sklearn-diabetes-ols-102-run-A1/),
native counting, before the provider migration) used five calls with native inputs of
886–1,532 tokens. These figures are not from the MIT-network acceptance run. A trajectory of that size has ample headroom in estimate mode.

## Pricing caveat

Budget pricing uses OpenAI list prices for gpt-5.4-mini (`configs/pilot.json`:
$0.75 / $0.075 cached / $4.50 per million input / cached input / output tokens). We could
not verify Parley's billing because its documentation requires an MIT login. **All cost
figures for Parley runs are estimates at OpenAI list price and may differ from what
Parley actually charges.** No Parley-specific prices are assumed. The six ledger rows
above sum to $0.0046 at OpenAI list price.

## Historical artifacts

Existing experiments and reports are unchanged, and each keeps the counting method it
originally recorded:

- Older prepared-v2 runs used the byte-based request guard described in
  `docs/controller-repair-protocol.md`.
- Later runs used native `responses.input_tokens.count`.
- None of the artifacts retained before the provider migration used the new opt-in
  mode. The earlier native-count completed example is
  `reports/actions-runs/20261119T060422381488Z-sklearn-diabetes-ols-102-run-A1/`.
- The v11 acceptance exports under
  `reports/intended-host-acceptance/mit-network-20261130T013623Z/exports/` (completed and
  blocked) are estimate-mode runs: their `config.json` and `budget.json` record
  `local_conservative_estimate`.
