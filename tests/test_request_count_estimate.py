"""Opt-in local estimate: explicit selection, typed media handling, ledger and dispatch."""

import asyncio
import base64
import io
import json
import random
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from inspect_ai.model import (
    ChatMessageSystem,
    ChatMessageUser,
    ContentImage,
    GenerateConfig,
    get_model,
)
from inspect_ai.tool import tool
from PIL import Image

from reproscout.agent import bounded_generation_config
from reproscout.budget import Budget
from reproscout.reporting import report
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


def png(side: int) -> str:
    stream = io.BytesIO()
    Image.new("RGB", (side, side), "white").save(stream, format="PNG")
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode()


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
        ChatMessageUser(content=[ContentImage(image=png(768))]),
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


def test_literal_data_uri_in_text_is_counted_as_text(monkeypatch):
    monkeypatch.setenv(COUNTING_ENV, ESTIMATE_COUNTING)
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    payload = "".join(random.Random(42).choices(alphabet, k=20000))
    text = "data:image/png;base64," + payload
    result = run(fake_model(AsyncMock()), [ChatMessageUser(content=text)])
    assert result["estimate_image_count"] == 0
    # Raw token count must reflect the 20k characters of text (review case: 13,658).
    assert result["estimate_raw_tokens"] > 10000
    assert result["estimated_input_tokens"] >= 1.25 * result["estimate_raw_tokens"] + 512


def test_ordinary_text_starting_with_data_is_counted(monkeypatch):
    monkeypatch.setenv(COUNTING_ENV, ESTIMATE_COUNTING)
    result = run(fake_model(AsyncMock()), [ChatMessageUser(content="data: a table of results")])
    assert result["estimate_image_count"] == 0
    wire = {
        "input": [],
        "tools": [{"type": "function", "description": "data:image/png;base64,QUJD" * 50}],
    }
    assert conservative_estimate(wire)["estimate_raw_tokens"] > 100


def test_typed_input_image_uses_allowance_and_refuses_unbounded_images():
    small = {"input": [{"type": "input_image", "detail": "auto", "image_url": png(1024)}]}
    result = conservative_estimate(small)
    assert result["estimate_image_count"] == 1
    assert result["estimate_raw_tokens"] < 50
    for item in (
        {"type": "input_image", "detail": "auto", "image_url": png(1100)},
        {"type": "input_image", "detail": "original", "image_url": png(64)},
        {"type": "input_image", "detail": "auto", "image_url": "https://example.org/x.png"},
    ):
        with pytest.raises(ValueError, match="Local estimate"):
            conservative_estimate({"input": [item]})


def test_estimate_refuses_actual_file_and_audio_items():
    with pytest.raises(ValueError, match="file or audio"):
        conservative_estimate({"input": [{"type": "input_file", "file_data": "AA"}]})
    with pytest.raises(ValueError, match="file or audio"):
        conservative_estimate({"input": [{"type": "input_audio"}]})
    # A non-image data URI in text is just text.
    text = {"input": [{"type": "input_text", "text": "data:application/pdf;base64,AA"}]}
    assert conservative_estimate(text)["estimate_image_count"] == 0


def test_encrypted_reasoning_is_recorded_structurally():
    wire = {"input": [{"type": "reasoning", "encrypted_content": "gAAA" * 100, "summary": []}]}
    result = conservative_estimate(wire)
    assert result["estimate_encrypted_reasoning_items"] == 1
    assert result["estimate_encrypted_reasoning_chars"] == 400


@pytest.mark.parametrize("sample", MEASURED["samples"])
def test_recorded_parley_samples_were_over_estimates(sample):
    # Recorded-result assertions only: the estimator is not rerun on saved requests,
    # and these small samples do not prove a general never-under-reserve guarantee.
    assert sample["count_method"] == ESTIMATE_COUNTING
    assert sample["estimated_input_tokens"] >= sample["actual_input_tokens"]
    assert sample["estimated_input_tokens"] >= 1.25 * sample["estimate_raw_tokens"] + 512


def test_estimate_keeps_documented_headroom_for_dense_text():
    wire = {"input": [{"role": "user", "content": "復現 0.9312 " * 400}], "tools": []}
    result = conservative_estimate(wire)
    assert result["estimated_input_tokens"] >= 1.25 * result["estimate_raw_tokens"] + 512


class Stop(Exception):
    pass


def dispatches(mode):
    model = get_model(
        "openai/gpt-5.4-mini-2026-03-17",
        api_key="test-key",
        base_url="http://127.0.0.1:9/v1",
        memoize=False,
    )
    create = AsyncMock(side_effect=Stop())
    model.api.client.responses.create = create
    config = bounded_generation_config(64, "low", mode)
    with pytest.raises(Stop):
        asyncio.run(model.generate([ChatMessageUser(content="hi")], config=config))
    return create.call_args_list


def test_opt_in_generation_is_exactly_one_dispatch_matching_counted_reasoning():
    calls = dispatches(ESTIMATE_COUNTING)
    assert len(calls) == 1
    assert calls[0].kwargs["reasoning"] == {"effort": "low"}
    assert calls[0].kwargs["max_output_tokens"] == 64


def test_native_generation_config_is_unchanged_and_keeps_inherited_probe():
    config = bounded_generation_config(4096, "low", NATIVE_COUNTING)
    assert config == GenerateConfig(
        max_tokens=4096, max_retries=0, parallel_tool_calls=False, reasoning_effort="low"
    )
    # Documented inherited Inspect behaviour: an uncapped summary probe precedes the call.
    calls = dispatches(NATIVE_COUNTING)
    assert len(calls) == 2
    assert "max_output_tokens" not in calls[0].kwargs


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


def report_run(tmp_path, summary):
    (tmp_path / "manifest.json").write_text(json.dumps({"title": "t", "questions": {}}))
    (tmp_path / "summary.json").write_text(json.dumps(summary))
    return report(tmp_path).read_text()


def test_report_shows_counting_provenance_only_when_present(tmp_path):
    native = report_run(tmp_path, {"model_calls": 1})
    assert "Request counting" not in native
    html = report_run(
        tmp_path,
        {
            "model_calls": 1,
            "request_counting": ESTIMATE_COUNTING,
            "request_counting_note": "Empirical local token estimate",
            "pricing_basis": "OpenAI list prices; provider charges not verified",
        },
    )
    assert "Request counting:</strong> local_conservative_estimate" in html
    assert "OpenAI list prices" in html
    assert '<a href="budget.json">Per-call budget ledger</a>' in html
