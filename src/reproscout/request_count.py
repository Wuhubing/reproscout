"""Count the complete Responses request using the pinned Inspect conversion adapter.

Private conversion helpers are isolated here and pinned to Inspect 0.3.290. By
default no fallback tokenizer is allowed: opaque reasoning must be counted by the
provider. An empirical local estimate exists only as an explicit opt-in for
OpenAI-compatible providers (such as MIT Parley) that do not implement
``POST /v1/responses/input_tokens``; it is never selected automatically.
"""

import base64
import hashlib
import io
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
# Image allowance for the current view_image path only: images are thumbnailed to at
# most 1024x1024 and sent at the default ("auto") detail. Per the OpenAI vision guide
# (https://developers.openai.com/api/docs/guides/images-vision, checked 2026-11-29),
# gpt-5.4-mini uses 32 px patches, a 2,500-patch budget and a 1.2 multiplier, so a
# 1024x1024 image costs at most 32 x 32 = 1,024 patches x 1.2 = 1,229 tokens. The
# 3,000-token allowance keeps headroom. Images that are not inline, exceed 1024 px, or
# request another detail level are refused rather than estimated.
ESTIMATE_IMAGE_TOKENS = 3000
ESTIMATE_IMAGE_MAX_SIDE = 1024
ESTIMATE_IMAGE_DETAILS = (None, "auto", "low", "high")
MEDIA_REFUSED = {"input_file", "input_audio"}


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
    """Input tokens to reserve: the native count, or the opt-in local estimate."""
    if counts["count_method"] == ESTIMATE_COUNTING:
        return counts["estimated_input_tokens"]
    return counts["native_input_tokens"]


def _image_side(url) -> int:
    """Largest pixel side of an inline image; refuse anything that cannot be bounded."""
    if not isinstance(url, str) or not url.startswith("data:image/") or ";base64," not in url:
        raise ValueError("Local estimate can only bound inline base64 images")
    from PIL import Image

    data = base64.b64decode(url.split(";base64,", 1)[1], validate=False)
    with Image.open(io.BytesIO(data)) as image:
        return max(image.size)


def conservative_estimate(wire: dict) -> dict:
    """Locally estimate the input tokens of a Responses request without the network.

    This is an empirical estimate, not a proven bound. The canonical JSON of the wire
    request (input, tools, reasoning) is tokenized with o200k_base, multiplied by
    ESTIMATE_MULTIPLIER and padded by a fixed margin. Only typed ``input_image`` parts in
    ``input`` are treated as images: their ``image_url`` is removed from the text and
    charged ESTIMATE_IMAGE_TOKENS each. Every other string, including text that happens
    to start with ``data:``, is tokenized normally. File and audio items are refused.

    Encrypted reasoning items are tokenized as ciphertext. The provider decodes them
    and may charge a different number of tokens; no bound is proven for that relation.
    The estimate exceeded actual usage only in small measured requests for
    gpt-5.4-mini on MIT Parley (docs/parley-provider.md). An underestimate is detected
    only after the call settles (Budget.settle), when the money is already spent.
    """
    import tiktoken

    stats = {"images": 0, "reasoning_items": 0, "reasoning_chars": 0}

    def strip(value):
        if isinstance(value, list):
            return [strip(v) for v in value]
        if not isinstance(value, dict):
            return value
        kind = value.get("type")
        if kind in MEDIA_REFUSED:
            raise ValueError("Local estimate cannot bound file or audio inputs")
        if kind == "input_image":
            if value.get("detail") not in ESTIMATE_IMAGE_DETAILS:
                raise ValueError("Local estimate cannot bound this image detail level")
            if _image_side(value.get("image_url")) > ESTIMATE_IMAGE_MAX_SIDE:
                raise ValueError("Local estimate cannot bound images above 1024 px")
            stats["images"] += 1
            return {k: ("" if k == "image_url" else strip(v)) for k, v in value.items()}
        if kind == "reasoning" and value.get("encrypted_content"):
            stats["reasoning_items"] += 1
            stats["reasoning_chars"] += len(str(value["encrypted_content"]))
        return {k: strip(v) for k, v in value.items()}

    counted = {**wire, "input": strip(wire.get("input", []))}
    canonical = json.dumps(counted, sort_keys=True, ensure_ascii=False)
    encoding = tiktoken.get_encoding(ESTIMATE_ENCODING)
    raw = len(encoding.encode(canonical, disallowed_special=()))
    estimate = (
        math.ceil(raw * ESTIMATE_MULTIPLIER)
        + ESTIMATE_MARGIN_TOKENS
        + stats["images"] * ESTIMATE_IMAGE_TOKENS
    )
    return {
        "estimated_input_tokens": estimate,
        "count_method": ESTIMATE_COUNTING,
        "estimate_encoding": encoding.name,
        "estimate_multiplier": ESTIMATE_MULTIPLIER,
        "estimate_margin_tokens": ESTIMATE_MARGIN_TOKENS,
        "estimate_image_tokens_each": ESTIMATE_IMAGE_TOKENS,
        "estimate_image_count": stats["images"],
        "estimate_encrypted_reasoning_items": stats["reasoning_items"],
        "estimate_encrypted_reasoning_chars": stats["reasoning_chars"],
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
