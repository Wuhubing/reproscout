"""Opt-in conservative estimate: explicit selection, over-reservation and ledger records."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from inspect_ai.model import ChatMessageSystem, ChatMessageUser, ContentImage, GenerateConfig
from inspect_ai.tool import tool

from reproscout.budget import Budget
from reproscout.request_count import (
    COUNTING_ENV,
    ESTIMATE_COUNTING,
    NATIVE_COUNTING,
    conservative_estimate,
    count_request,
    counting_mode,
    reservation_input_tokens,
)

ROOT = Path(__file__).resolve().parents[1]
MEASURED = json.loads((ROOT / "audits/parley-count-estimate.json").read_text())


@tool
def inspect_file():
    async def execute(path: str) -> str:
        """Read a file.

        Args:
            path: File path.
        """
        return path

    return execute


def fake_model(counter):
    client = SimpleNamespace(responses=SimpleNamespace(input_tokens=SimpleNamespace(count=counter)))
    api = SimpleNamespace(
        responses_api=True,
        responses_phase=False,
        api_model_name=lambda: "gpt-5.4-mini-2026-03-17",
        is_latest=lambda: False,
        client=Mock(),
    )
    api.client.with_options.return_value = client
    return SimpleNamespace(api=api)


def run(model, messages, mode=None):
    config = GenerateConfig(reasoning_effort="low")
    return asyncio.run(count_request(model, messages, [inspect_file()], config, mode=mode))


def test_default_mode_is_native_and_still_refuses_fallback(monkeypatch):
    monkeypatch.delenv(COUNTING_ENV, raising=False)
    assert counting_mode() == NATIVE_COUNTING
    assert counting_mode({COUNTING_ENV: ""}) == NATIVE_COUNTING
    counter = AsyncMock(return_value=SimpleNamespace(input_tokens=1234))
    model = fake_model(counter)
    messages = [ChatMessageUser(content="Read the provided file.")]
    result = run(model, messages)
    assert result["count_method"] == "responses.input_tokens.count/full-request"
    assert set(result) == {
        "native_input_tokens",
        "count_method",
        "request_sha256",
        "legacy_input_bound",
        "opaque_reasoning_bytes",
    }
    assert reservation_input_tokens(result) == 1234
    # Endpoint failure (e.g. Parley's 404) is never replaced by the local estimate.
    counter.side_effect = RuntimeError("404 Cannot POST /v1/responses/input_tokens")
    with pytest.raises(RuntimeError, match="Cannot POST"):
        run(model, messages)
    monkeypatch.setenv(COUNTING_ENV, NATIVE_COUNTING)
    with pytest.raises(RuntimeError, match="Cannot POST"):
        run(model, messages)


def test_bad_mode_fails_loudly(monkeypatch):
    monkeypatch.setenv(COUNTING_ENV, "local_estimate")
    with pytest.raises(ValueError, match="Unknown REPROSCOUT_REQUEST_COUNTING"):
        counting_mode()
    counter = AsyncMock()
    with pytest.raises(ValueError, match="Unknown"):
        run(fake_model(counter), [ChatMessageUser(content="x")])
    counter.assert_not_called()


def test_opt_in_estimate_skips_network_and_records_parameters(monkeypatch):
    monkeypatch.setenv(COUNTING_ENV, ESTIMATE_COUNTING)
    counter = AsyncMock()
    messages = [
        ChatMessageSystem(content="You are ReproScout."),
        ChatMessageUser(content=[ContentImage(image="data:image/png;base64," + "A" * 40000)]),
    ]
    result = run(fake_model(counter), messages)
    counter.assert_not_called()
    assert result["count_method"] == ESTIMATE_COUNTING
    assert result["estimate_encoding"] == "o200k_base"
    assert result["estimate_multiplier"] == 1.25
    assert result["estimate_margin_tokens"] == 512
    assert result["estimate_image_count"] == 1
    # The base64 payload is replaced by the per-image bound, not tokenized.
    raw = result["estimate_raw_tokens"]
    assert raw < 500
    expected = -(-raw * 125 // 100) + 512 + 3000
    assert result["estimated_input_tokens"] == expected
    assert reservation_input_tokens(result) == expected
    assert "native_input_tokens" not in result


def test_estimate_refuses_unboundable_media():
    with pytest.raises(ValueError, match="non-image"):
        conservative_estimate({"input": [{"file_data": "data:application/pdf;base64,AA"}]})
    with pytest.raises(ValueError, match="file or audio"):
        conservative_estimate({"input": [{"type": "input_audio"}]})


@pytest.mark.parametrize("sample", MEASURED["samples"])
def test_recorded_parley_samples_never_underestimate(sample):
    assert sample["count_method"] == ESTIMATE_COUNTING
    assert sample["estimated_input_tokens"] >= sample["actual_input_tokens"]
    # Keep the documented headroom: raw o200k tokens x 1.25 + 512 (+ images).
    assert sample["estimated_input_tokens"] >= 1.25 * sample["estimate_raw_tokens"] + 512


def test_estimate_at_least_raw_tokens_for_dense_text():
    wire = {"input": [{"role": "user", "content": "復現 0.9312 " * 400}], "tools": []}
    result = conservative_estimate(wire)
    assert result["estimated_input_tokens"] >= 1.25 * result["estimate_raw_tokens"] + 512


def test_ledger_records_method_and_estimate_delta():
    budget = Budget()
    counts = conservative_estimate({"input": "hello", "tools": [], "reasoning": {}})
    budget.reserve(reservation_input_tokens(counts), counts)
    assert budget.request_checks[-1]["count_method"] == ESTIMATE_COUNTING
    budget.settle({"input_tokens": 100, "output_tokens": 5}, "gpt-5.4-mini")
    call = budget.calls[-1]
    assert call["count_method"] == ESTIMATE_COUNTING
    assert call["estimate_encoding"] == "o200k_base"
    assert call["estimate_minus_actual_input_tokens"] == counts["estimated_input_tokens"] - 100
    assert call["estimate_to_actual_ratio"] == round(counts["estimated_input_tokens"] / 100, 4)


def test_native_ledger_has_no_estimate_fields():
    budget = Budget()
    budget.reserve(100, {"native_input_tokens": 100, "count_method": "native"})
    budget.settle({"input_tokens": 100, "output_tokens": 5}, "gpt-5.4-mini")
    call = budget.calls[-1]
    assert "estimate_minus_actual_input_tokens" not in call
    assert "estimate_to_actual_ratio" not in call
