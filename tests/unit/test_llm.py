"""T1.1: LLMClient and FakeLLM. No test here uses the network."""

import asyncio
import json
import logging
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.llm import (
    ChatModel,
    EchoModel,
    FakeLLM,
    LLMClient,
    LLMError,
    LLMReply,
    ToolCall,
    build_model,
)
from app.core.prompts import SystemPrompt
from tests.conftest import SECRET_TEXT

KEY = "synthetic-llm-key"
MESSAGES = [{"role": "user", "content": SECRET_TEXT}]
PROMPT = SystemPrompt("test_v1", "synthetic rules")
TOOLS = [{"type": "function", "function": {"name": "get_leave", "parameters": {}}}]
REPLY_TEXT = "synthetic private reply"
Handler = Callable[[httpx.Request], Any]


def make_settings(**changes: Any) -> Settings:
    values: dict[str, Any] = {
        "app_env": "test",
        "llm_provider": "deepseek",
        "llm_base_url": "https://llm.example",
        "llm_model": "test-model",
        "llm_api_key": KEY,
        "llm_max_retries": 2,
        "llm_timeout_seconds": 5,
        "llm_price_input_usd": "1",
        "llm_price_cached_input_usd": "0.1",
        "llm_price_output_usd": "2",
        "llm_usd_to_lkr": "100",
    }
    return Settings(_env_file=None, **(values | changes))


def good_response(**message: Any) -> httpx.Response:
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 500,
        "prompt_tokens_details": {"cached_tokens": 400},
    }
    body = {"choices": [{"message": {"content": REPLY_TEXT} | message}], "usage": usage}
    return httpx.Response(200, json=body)


def run_chat(
    handler: Handler, tools: list[dict[str, Any]] | None = None, **changes: Any
) -> tuple[LLMReply | LLMError, list[float]]:
    """Call chat() with a pretend server. Returns the result and the pauses between tries."""
    pauses: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        pauses.append(seconds)

    client = LLMClient(make_settings(**changes), httpx.MockTransport(handler), fake_sleep)
    try:
        return asyncio.run(client.chat(MESSAGES, tools, prompt=PROMPT)), pauses
    except LLMError as error:
        return error, pauses


def test_T1_1_chat_sends_request_and_reads_reply() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return good_response()

    reply, pauses = run_chat(handler)

    assert isinstance(reply, LLMReply)
    assert reply.content == REPLY_TEXT
    assert pauses == []
    assert str(seen[0].url) == "https://llm.example/chat/completions"
    assert seen[0].headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(seen[0].content) == {
        "model": "test-model",
        "messages": [{"role": "system", "content": PROMPT.text}, *MESSAGES],
    }


def test_T1_1_chat_sends_tools_and_reads_tool_calls() -> None:
    call = {"id": "c1", "type": "function", "function": {"name": "get_leave", "arguments": "{}"}}
    seen: list[Any] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return good_response(content=None, tool_calls=[call])

    reply, _ = run_chat(handler, tools=TOOLS)

    assert isinstance(reply, LLMReply)
    assert seen[0]["tools"] == TOOLS
    assert reply.content == ""
    assert reply.tool_calls == (ToolCall("c1", "get_leave", "{}"),)


@pytest.mark.parametrize(
    "problem", [429, 500, 503, httpx.ConnectError("x"), httpx.ReadTimeout("x")]
)
def test_T1_1_temporary_failure_is_retried(problem: int | Exception) -> None:
    tries = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal tries
        tries += 1
        if tries == 3:
            return good_response()
        if isinstance(problem, Exception):
            raise problem
        return httpx.Response(problem)

    reply, pauses = run_chat(handler)

    assert isinstance(reply, LLMReply)
    assert pauses == [1.0, 2.0]


@pytest.mark.parametrize(
    ("response", "reason", "pauses"),
    [
        (httpx.Response(503), "http_503", [1.0, 2.0]),  # gives up after 3 tries
        (httpx.Response(401), "http_401", []),  # wrong key: no retry
        (httpx.Response(402), "http_402", []),  # no balance: no retry
        (httpx.Response(200, text="not json"), "bad_response", []),
        (httpx.Response(200, json={"choices": []}), "bad_response", []),
    ],
)
def test_T1_1_failure_gives_llm_error(
    response: httpx.Response, reason: str, pauses: list[float]
) -> None:
    error, waited = run_chat(lambda request: response)

    assert isinstance(error, LLMError)
    assert error.reason == reason
    assert waited == pauses


def test_T1_1_slow_reply_times_out() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(10)
        return good_response()

    error, _ = run_chat(handler, llm_timeout_seconds=0.01, llm_max_retries=0)

    assert isinstance(error, LLMError)
    assert error.reason == "timeout"


def test_T1_1_tokens_and_cost_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="app.llm")

    reply, _ = run_chat(lambda request: good_response())

    # (600 x $1 + 400 cached x $0.1 + 500 x $2) / 1 million x 100 LKR
    assert isinstance(reply, LLMReply)
    assert reply.cost_lkr == Decimal("0.164")
    for part in ("model=test-model", "input_tokens=1000", "cached_tokens=400"):
        assert part in caplog.text
    for part in ("output_tokens=500", "attempts=1", "ms=", "cost_lkr=0.1640"):
        assert part in caplog.text


def test_T1_1_cost_is_unknown_without_exchange_rate(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="app.llm")

    reply, _ = run_chat(lambda request: good_response(), llm_usd_to_lkr=None)

    assert isinstance(reply, LLMReply)
    assert reply.cost_lkr is None
    assert "cost_lkr=unknown" in caplog.text


def test_T1_1_content_and_key_are_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    tool_call = {"id": "c1", "function": {"name": "get_leave", "arguments": SECRET_TEXT}}

    reply, _ = run_chat(lambda request: good_response(tool_calls=[tool_call]))
    error, _ = run_chat(lambda request: httpx.Response(400, text=f"{SECRET_TEXT} {KEY}"))

    assert "llm ok" in caplog.text and "llm failed" in caplog.text
    for private in (SECRET_TEXT, REPLY_TEXT, KEY):
        assert private not in caplog.text
        assert private not in repr(reply) + repr(error) + repr(make_settings())


def test_T1_1_deepseek_only_in_development() -> None:
    for change in ({"llm_provider": "DeepSeek"}, {"llm_base_url": "https://api.deepseek.com"}):
        with pytest.raises(ValueError, match="development only"):
            LLMClient(make_settings(app_env="production", **change))
    LLMClient(make_settings(app_env="production", llm_provider="other"))


def test_T1_1_missing_key_is_refused() -> None:
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        LLMClient(make_settings(llm_api_key=""))


def test_T1_1_env_example_has_names_and_rate_but_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LLM_API_KEY", "LLM_USD_TO_LKR"):
        monkeypatch.delenv(name, raising=False)
    example = Path(__file__).parents[2] / ".env.example"

    settings = Settings(_env_file=example)

    assert settings.llm_api_key.get_secret_value() == ""
    assert settings.llm_usd_to_lkr == Decimal("335")
    for name in ("LLM_PROVIDER=", "LLM_BASE_URL=", "LLM_MODEL=", "LLM_API_KEY=\n"):
        assert name in example.read_text()


def test_T1_1_fake_llm_replays_script() -> None:
    fake = FakeLLM(["first", LLMReply("second"), LLMError("timeout")])
    model: ChatModel = fake

    assert asyncio.run(model.chat(MESSAGES, prompt=PROMPT)).content == "first"
    assert asyncio.run(model.chat(MESSAGES, TOOLS, prompt=PROMPT)).content == "second"
    with pytest.raises(LLMError, match="timeout"):
        asyncio.run(model.chat(MESSAGES, prompt=PROMPT))
    with pytest.raises(AssertionError, match="no scripted replies"):
        asyncio.run(model.chat(MESSAGES, prompt=PROMPT))
    assert fake.calls[:2] == [(MESSAGES, None), (MESSAGES, TOOLS)]


def test_T1_1_tests_cannot_call_the_real_api() -> None:
    with pytest.raises(RuntimeError, match="must not call the real LLM API"):
        asyncio.run(LLMClient(make_settings()).chat(MESSAGES, prompt=PROMPT))


def test_T1_6_echo_is_only_for_development_without_a_key() -> None:
    def settings(env: str, key: str) -> Settings:
        return Settings(_env_file=None, app_env=env, llm_api_key=SecretStr(key))

    assert isinstance(build_model(settings("local", "")), EchoModel)
    assert isinstance(build_model(settings("local", "synthetic-key")), LLMClient)
    for key in ("", "synthetic-key"):  # no key, or DeepSeek outside development
        with pytest.raises(ValueError):
            build_model(settings("production", key))
