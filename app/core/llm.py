"""The one door between XHR and the language model (LLM).

    client = LLMClient(get_settings())
    reply = await client.chat([{"role": "user", "content": "Hello"}], prompt=SYSTEM_PROMPT)

`LLMClient` works with any provider that has an OpenAI-compatible API; the provider, model
and prices come from settings. `FakeLLM` replays scripted replies, for tests.

Logging rule: only counts, model, prompt version, timing and cost. Never the messages, the
reply, tool arguments, the provider's error text or the API key.
"""

import asyncio
import copy
import logging
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol

import httpx

from app.core.config import Settings
from app.core.prompts import SystemPrompt

logger = logging.getLogger("app.llm")

Message = dict[str, Any]
Tool = dict[str, Any]

# Temporary problems: too many requests, or trouble on the provider's side.
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
# DeepSeek is for development only (decision 0004).
DEVELOPMENT_ENVS = {"local", "test"}
MILLION = Decimal(1_000_000)


class LLMError(Exception):
    """The model gave no usable answer. `reason` is a short code, safe to log."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# repr=False keeps message text out of logs if one of these objects is ever printed.
@dataclass(frozen=True)
class ToolCall:
    """The model asks us to run a tool. `arguments` is unchecked JSON text from the model."""

    id: str
    name: str
    arguments: str = field(repr=False)


@dataclass(frozen=True)
class Usage:
    """Token counts. `cached_input_tokens` is the cheaper part of `input_tokens`."""

    input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class LLMReply:
    content: str = field(repr=False)
    tool_calls: tuple[ToolCall, ...] = ()
    usage: Usage = Usage()
    cost_lkr: Decimal | None = None  # None = unknown

    def as_message(self) -> Message:
        """This reply as the model's own message, to send back with the tool results."""
        calls = [
            {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
            for c in self.tool_calls
        ]
        return {"role": "assistant", "content": self.content, "tool_calls": calls}


class ChatModel(Protocol):
    """What the rest of the app needs. Both LLMClient and FakeLLM fit this shape."""

    async def chat(
        self, messages: list[Message], tools: list[Tool] | None = None, *, prompt: SystemPrompt
    ) -> LLMReply: ...


def cost_in_lkr(usage: Usage, settings: Settings) -> Decimal | None:
    """Price of one call in LKR, or None when the exchange rate is not set."""
    if settings.llm_usd_to_lkr is None:
        return None
    fresh_tokens = usage.input_tokens - usage.cached_input_tokens
    usd = (
        fresh_tokens * settings.llm_price_input_usd
        + usage.cached_input_tokens * settings.llm_price_cached_input_usd
        + usage.output_tokens * settings.llm_price_output_usd
    ) / MILLION
    return usd * settings.llm_usd_to_lkr


def _read_reply(data: Any, settings: Settings) -> LLMReply:
    """Turn the provider's JSON into an LLMReply. Raises if a needed part is missing."""
    message = data["choices"][0]["message"]
    calls = tuple(
        ToolCall(call["id"], call["function"]["name"], call["function"]["arguments"])
        for call in message.get("tool_calls") or []
    )
    counts = data["usage"]
    details = counts.get("prompt_tokens_details") or {}
    usage = Usage(
        input_tokens=int(counts["prompt_tokens"]),
        cached_input_tokens=int(details.get("cached_tokens") or 0),
        output_tokens=int(counts["completion_tokens"]),
    )
    return LLMReply(message.get("content") or "", calls, usage, cost_in_lkr(usage, settings))


class LLMClient:
    """Calls the real model. Tests pass their own `transport` and `sleep`."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        is_deepseek = "deepseek" in f"{settings.llm_provider} {settings.llm_base_url}".lower()
        if is_deepseek and settings.app_env not in DEVELOPMENT_ENVS:
            raise ValueError("DeepSeek is for development only (decision 0004)")
        if not settings.llm_api_key.get_secret_value():
            raise ValueError("LLM_API_KEY is not set")
        self._settings = settings
        self._transport = transport
        self._sleep = sleep

    async def chat(
        self, messages: list[Message], tools: list[Tool] | None = None, *, prompt: SystemPrompt
    ) -> LLMReply:
        """Send the rules, then the conversation. Raises LLMError if there is no reply."""
        rules = {"role": "system", "content": prompt.text}
        body: dict[str, Any] = {
            "model": self._settings.llm_model,
            "messages": [rules, *messages],
        }
        if tools:
            body["tools"] = tools
        started = time.perf_counter()
        tries = self._settings.llm_max_retries + 1
        reason = ""

        async with self._http() as http:
            for attempt in range(1, tries + 1):
                if attempt > 1:
                    await self._sleep(2.0 ** (attempt - 2))  # 1 s, 2 s, 4 s, ...
                result, retry = await self._try_once(http, body)
                if isinstance(result, LLMReply):
                    self._log_success(result, prompt, attempt, started)
                    return result
                reason = result
                if not retry:
                    break

        logger.warning(
            "llm failed prompt_version=%s provider=%s model=%s reason=%s attempts=%d ms=%.0f",
            prompt.version,
            self._settings.llm_provider,
            self._settings.llm_model,
            reason,
            attempt,
            (time.perf_counter() - started) * 1000,
        )
        raise LLMError(reason)

    def _http(self) -> httpx.AsyncClient:
        key = self._settings.llm_api_key.get_secret_value()
        return httpx.AsyncClient(
            base_url=self._settings.llm_base_url,
            headers={"Authorization": f"Bearer {key}"},
            timeout=self._settings.llm_timeout_seconds,
            transport=self._transport,
        )

    async def _try_once(
        self, http: httpx.AsyncClient, body: dict[str, Any]
    ) -> tuple[LLMReply | str, bool]:
        """One request. Returns (reply, False), or (reason, whether to try again)."""
        try:
            # httpx's own timeout restarts whenever a byte arrives, and DeepSeek can send
            # blank lines while it is busy. This one limits the whole request.
            async with asyncio.timeout(self._settings.llm_timeout_seconds):
                response = await http.post("chat/completions", json=body)
        except (TimeoutError, httpx.TimeoutException):
            return "timeout", True
        except httpx.TransportError:
            return "connection_error", True
        if response.status_code != 200:
            return f"http_{response.status_code}", response.status_code in RETRY_STATUSES
        try:
            return _read_reply(response.json(), self._settings), False
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            return "bad_response", False

    def _log_success(
        self, reply: LLMReply, prompt: SystemPrompt, attempt: int, started: float
    ) -> None:
        logger.info(
            "llm ok prompt_version=%s provider=%s model=%s input_tokens=%d cached_tokens=%d "
            "output_tokens=%d tool_calls=%d attempts=%d ms=%.0f cost_lkr=%s",
            prompt.version,
            self._settings.llm_provider,
            self._settings.llm_model,
            reply.usage.input_tokens,
            reply.usage.cached_input_tokens,
            reply.usage.output_tokens,
            len(reply.tool_calls),
            attempt,
            (time.perf_counter() - started) * 1000,
            "unknown" if reply.cost_lkr is None else f"{reply.cost_lkr:.4f}",
        )


class EchoModel:
    """Repeats the last message. Development only, for when there is no LLM_API_KEY."""

    async def chat(
        self, messages: list[Message], tools: list[Tool] | None = None, *, prompt: SystemPrompt
    ) -> LLMReply:
        """Return the newest message unchanged."""
        return LLMReply(messages[-1]["content"])


def build_model(settings: Settings) -> ChatModel:
    """The real model, or the echo in development without a key. Raises if set up wrongly."""
    has_key = bool(settings.llm_api_key.get_secret_value())
    if not has_key and settings.app_env in DEVELOPMENT_ENVS:
        logger.warning("LLM_API_KEY is not set: the chat only repeats messages")
        return EchoModel()
    return LLMClient(settings)


class FakeLLM:
    """Replays scripted replies in order, without any network. For tests.

    fake = FakeLLM(["Hello!", LLMError("timeout")])

    Text becomes a reply; an error is raised. `calls` and `prompts` keep what was sent, for
    checking.
    """

    def __init__(self, script: Iterable[str | LLMReply | LLMError]) -> None:
        self._script = list(script)
        self.calls: list[tuple[list[Message], list[Tool] | None]] = []
        self.prompts: list[SystemPrompt] = []

    async def chat(
        self, messages: list[Message], tools: list[Tool] | None = None, *, prompt: SystemPrompt
    ) -> LLMReply:
        """Return the next scripted reply."""
        self.calls.append((copy.deepcopy(messages), copy.deepcopy(tools)))
        self.prompts.append(prompt)
        if not self._script:
            raise AssertionError("FakeLLM has no scripted replies left")
        step = self._script.pop(0)
        if isinstance(step, LLMError):
            raise step
        return LLMReply(step) if isinstance(step, str) else step
