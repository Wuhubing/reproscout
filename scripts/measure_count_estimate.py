"""Measure the opt-in local token estimate against real provider usage.

Drives ReproScout's real ``bounded_generate`` (count -> reserve -> generate -> settle)
outside Docker with the project's actual tool schemas. Intended for an
OpenAI-compatible provider without ``/responses/input_tokens`` (e.g. MIT Parley):

    OPENAI_API_KEY=... OPENAI_BASE_URL=https://parley.api.mit.edu/v1 \\
    REPROSCOUT_REQUEST_COUNTING=local_conservative_estimate \\
    uv run python scripts/measure_count_estimate.py audits/parley-count-estimate.json

Each request stays below ~2k input tokens and 256 output tokens. In estimate mode
ReproScout suppresses Inspect's reasoning-summary probe, so the six generations are
exactly six provider requests. Results are an empirical sample, not a proof.
"""

import asyncio
import base64
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from inspect_ai.agent import AgentState
from inspect_ai.model import (
    ChatMessageSystem,
    ChatMessageTool,
    ChatMessageUser,
    ContentImage,
    ContentText,
    get_model,
)
from PIL import Image

import reproscout.agent as agent_module
from reproscout.agent import INSTRUCTIONS
from reproscout.budget import Budget

MODEL = "openai/gpt-5.4-mini-2026-03-17"
ROOT = Path(__file__).resolve().parents[1]
TASK = (
    "Reproduce the reported test accuracy of the supplied classifier.\nQuestions:\n"
    '{"q1": "Test accuracy (%) after running the author\'s evaluation script"}'
)
CODE = (ROOT / "src/reproscout/budget.py").read_text()[:1500]


def capture(run: Path, constrained: bool):
    """Return the real bounded_generate closure and tool objects from build_agent."""
    captured = {}
    original = agent_module.react
    agent_module.react = lambda **kwargs: captured.update(kwargs)
    try:
        manifest = json.loads((ROOT / "manifests/pilot.json").read_text())
        config = {
            "max_model_calls": 20,
            "reasoning_effort": "low",
            "command_timeout_seconds": 60,
            "controlled_execution": constrained,
            "answer_types": {"q1": "number"},
        }
        budget = Budget(limit=0.25, max_output=256, max_input_tokens=60000)
        agent_module.build_agent(run, manifest, config, budget)
    finally:
        agent_module.react = original
    tools = captured["tools"] + [captured["submit"].tool]
    return captured["model"], tools, budget


def png(size: int) -> str:
    image = Image.effect_noise((size, size), 64).convert("RGB")
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode()


async def main(out: Path) -> None:
    os.environ.setdefault("INSPECT_EVAL_MODEL", MODEL)
    samples = []
    client = get_model().api.client.responses
    dispatch = client.create
    requests = 0

    async def counted(*args, **kwargs):
        nonlocal requests
        requests += 1
        return await dispatch(*args, **kwargs)

    client.create = counted
    with tempfile.TemporaryDirectory() as tmp:
        for constrained in (False, True):
            run = Path(tmp) / f"run-{int(constrained)}"
            run.mkdir()
            generate, tools, budget = capture(run, constrained)
            system = ChatMessageSystem(content=INSTRUCTIONS)
            state = AgentState(messages=[system, ChatMessageUser(content=TASK)])
            # Turn 1: system prompt, task and full tool schemas.
            state = await generate(state, tools)
            # Turn 2: continue with the provider's own reasoning/tool-call items and a
            # realistic code tool result (exercises encrypted reasoning round-trip).
            calls = state.output.message.tool_calls or []
            if calls:
                state.messages.append(
                    ChatMessageTool(
                        content="artifacts/step-001.stdout.txt\n" + CODE,
                        tool_call_id=calls[0].id,
                        function=calls[0].function,
                    )
                )
            else:
                state.messages.append(ChatMessageUser(content="Continue.\n" + CODE))
            state = await generate(state, tools)
            if not constrained:
                # Non-ASCII and numeric-dense text with tools.
                dense = AgentState(
                    messages=[
                        system,
                        ChatMessageUser(
                            content="復現結果: 精度 0.9312, 損失 0.2178; ¿Qué significa? "
                            + " ".join(f"{i * 0.731:.4f}" for i in range(120))
                        ),
                    ]
                )
                await generate(dense, tools)
                # Inline image (no tools, short text) to probe the per-image bound.
                image = AgentState(
                    messages=[
                        ChatMessageUser(
                            content=[
                                ContentText(text="Describe this plot in five words."),
                                ContentImage(image=png(768)),
                            ]
                        )
                    ]
                )
                await generate(image, [])
            for call in budget.calls:
                usage = call["usage"]
                actual = (
                    usage["input_tokens"]
                    + (usage.get("input_tokens_cache_read") or 0)
                    + (usage.get("input_tokens_cache_write") or 0)
                )
                samples.append(
                    {
                        "tool_set": "controlled" if constrained else "base",
                        "count_method": call["count_method"],
                        "estimated_input_tokens": call["estimated_input_tokens"],
                        "estimate_raw_tokens": call["estimate_raw_tokens"],
                        "estimate_image_count": call["estimate_image_count"],
                        "estimate_encrypted_reasoning_items": call[
                            "estimate_encrypted_reasoning_items"
                        ],
                        "estimate_encrypted_reasoning_chars": call[
                            "estimate_encrypted_reasoning_chars"
                        ],
                        "actual_input_tokens": actual,
                        "estimate_to_actual_ratio": call["estimate_to_actual_ratio"],
                        "raw_to_actual_ratio": round(call["estimate_raw_tokens"] / actual, 4),
                        "usage": usage,
                        "estimated_usd_at_openai_list_price": call["estimated_usd"],
                    }
                )
    result = {
        "model": MODEL,
        "provider_base_url": os.environ.get("OPENAI_BASE_URL", "default"),
        "measured_on": "2026-11-29",
        "scope": (
            "Empirical sample for this model, provider, tool sets and view_image path; "
            "small requests only; not a never-under-reserve guarantee"
        ),
        "provider_requests": requests,
        "samples": samples,
        "min_estimate_to_actual_ratio": min(s["estimate_to_actual_ratio"] for s in samples),
        "all_over_estimate": all(
            s["estimated_input_tokens"] >= s["actual_input_tokens"] for s in samples
        ),
        "total_estimated_usd_at_openai_list_price": round(
            sum(s["estimated_usd_at_openai_list_price"] for s in samples), 6
        ),
    }
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "samples"}, indent=2))
    for s in samples:
        print(
            s["tool_set"],
            s["estimate_image_count"],
            s["estimate_raw_tokens"],
            s["estimated_input_tokens"],
            s["actual_input_tokens"],
            s["estimate_to_actual_ratio"],
            s["estimate_encrypted_reasoning_items"],
            s["estimate_encrypted_reasoning_chars"],
        )


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
