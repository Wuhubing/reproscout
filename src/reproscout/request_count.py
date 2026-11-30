"""Count the complete Responses request using the pinned Inspect conversion adapter.

Private conversion helpers are isolated here and pinned to Inspect 0.3.290. By
default no fallback tokenizer is allowed: opaque reasoning must be counted by the
provider. A local conservative estimate exists only as an explicit opt-in for
OpenAI-compatible providers (such as MIT Parley) that do not implement
``POST /v1/responses/input_tokens``; it is never selected automatically.
"""

import hashlib
import json
import math
import os

from inspect_ai.model._openai_responses import openai_responses_inputs, openai_responses_tools
from inspect_ai.tool import ToolDef, ToolInfo

from .network import transport_retry

COUNTING_ENV = "REPROSCOUT_REQUEST_COUNTING"
NATIVE_COUNTING = "native_full_responses_request"
ESTIMATE_COUNTING = "local_conservative_estimate"
COUNTING_MODES = (NATIVE_COUNTING, ESTIMATE_COUNTING)
# Conservative estimate parameters (see docs/parley-provider.md for measured ratios).
ESTIMATE_ENCODING = "o200k_base"
ESTIMATE_MULTIPLIER = 1.25
ESTIMATE_MARGIN_TOKENS = 512
# Images are thumbnailed to at most 1024x1024 by view_image. Patch-based billing for
# gpt-5 mini models is at most 1536 patches x 1.62 = 2489 tokens; tile-based billing at
# high detail is at most 85 + 170 x 16 = 2805 tokens. 3000 bounds both.
ESTIMATE_IMAGE_TOKENS = 3000


def counting_mode(environ=None) -> str:
    """Return the explicitly selected counting mode; unset means native counting."""
    value = (os.environ if environ is None else environ).get(COUNTING_ENV, "")
    if value == "":
        return NATIVE_COUNTING
    if value not in COUNTING_MODES:
        raise ValueError(
            f"Unknown {COUNTING_ENV}={value!r}; expected one of {', '.join(COUNTING_MODES)}"
        )
    return value


def reservation_input_tokens(counts: dict) -> int:
    """Input tokens to reserve: the native count, or the opt-in conservative estimate."""
    if counts["count_method"] == ESTIMATE_COUNTING:
        return counts["estimated_input_tokens"]
    return counts["native_input_tokens"]


def conservative_estimate(wire: dict) -> dict:
    """Over-estimate the input tokens of a complete Responses request without the network.

    The canonical JSON of the full wire request (input, tools, reasoning) is tokenized
    with o200k_base, multiplied by ESTIMATE_MULTIPLIER, and padded by a fixed margin.
    Inline images are removed from the text and charged ESTIMATE_IMAGE_TOKENS each.
    Other inline media cannot be bounded and are refused.
    """
    import tiktoken

    images = 0

    def strip(value):
        nonlocal images
        if isinstance(value, str) and value.startswith("data:"):
            if not value.startswith("data:image/"):
                raise ValueError("Conservative estimate cannot bound non-image inline media")
            images += 1
            return ""
        if isinstance(value, list):
            return [strip(v) for v in value]
        if isinstance(value, dict):
            if value.get("type") in {"input_file", "input_audio"}:
                raise ValueError("Conservative estimate cannot bound file or audio inputs")
            return {k: strip(v) for k, v in value.items()}
        return value

    canonical = json.dumps(strip(wire), sort_keys=True, ensure_ascii=False)
    encoding = tiktoken.get_encoding(ESTIMATE_ENCODING)
    raw = len(encoding.encode(canonical, disallowed_special=()))
    estimate = (
        math.ceil(raw * ESTIMATE_MULTIPLIER)
        + ESTIMATE_MARGIN_TOKENS
        + images * ESTIMATE_IMAGE_TOKENS
    )
    return {
        "estimated_input_tokens": estimate,
        "count_method": ESTIMATE_COUNTING,
        "estimate_encoding": encoding.name,
        "estimate_multiplier": ESTIMATE_MULTIPLIER,
        "estimate_margin_tokens": ESTIMATE_MARGIN_TOKENS,
        "estimate_image_tokens_each": ESTIMATE_IMAGE_TOKENS,
        "estimate_image_count": images,
        "estimate_raw_tokens": raw,
    }


def request_sizes(messages, schemas):
    """Measure the historical byte bound without exposing opaque payload contents."""
    opaque_bytes = 0

    def transform(value):
        nonlocal opaque_bytes
        if isinstance(value, str) and value.startswith("data:image/"):
            return "X" * 8192
        if isinstance(value, list):
            return [transform(v) for v in value]
        if isinstance(value, dict):
            if value.get("type") == "reasoning" and value.get("redacted"):
                opaque_bytes += len(str(value.get("reasoning", "")).encode())
            return {k: transform(v) for k, v in value.items()}
        return value

    encoded = json.dumps(transform({"messages": messages, "tools": schemas}), ensure_ascii=False)
    return {
        "legacy_input_bound": len(encoded.encode()) + 8192,
        "opaque_reasoning_bytes": opaque_bytes,
    }


async def count_request(model, messages, tools, config, audit_path=None, mode=None):
    """Count messages, images, encrypted reasoning and tool schemas together."""
    mode = counting_mode() if mode is None else counting_mode({COUNTING_ENV: mode})
    api = model.api
    if not getattr(api, "responses_api", False):
        raise ValueError("Native Responses token counting is required; no fallback is allowed")
    infos = []
    for item in tools:
        definition = ToolDef(item)
        infos.append(
            ToolInfo(
                name=definition.name,
                description=definition.description,
                parameters=definition.parameters,
            )
        )
    wire = {
        "model": api.api_model_name(),
        "input": await openai_responses_inputs(messages, api, synthesize_phase=api.responses_phase),
        "tools": openai_responses_tools(
            infos, api.api_model_name(), config, is_latest=api.is_latest()
        ),
        "reasoning": {"effort": config.reasoning_effort},
        "parallel_tool_calls": False,
    }
    request_digest = hashlib.sha256(json.dumps(wire, sort_keys=True).encode()).hexdigest()
    schemas = [
        {
            "name": t.name,
            "description": t.description,
            "parameters": t.parameters.model_dump(mode="json"),
        }
        for t in infos
    ]
    if mode == ESTIMATE_COUNTING:
        return {
            **conservative_estimate(wire),
            "request_sha256": request_digest,
            **request_sizes([m.model_dump(mode="json") for m in messages], schemas),
        }
    client = api.client.with_options(max_retries=0, timeout=60)
    response = await transport_retry(
        lambda: client.responses.input_tokens.count(**wire),
        kind="count",
        audit_path=audit_path,
        request_sha256=request_digest,
    )
    return {
        "native_input_tokens": response.input_tokens,
        "count_method": "responses.input_tokens.count/full-request",
        "request_sha256": request_digest,
        **request_sizes([m.model_dump(mode="json") for m in messages], schemas),
    }
