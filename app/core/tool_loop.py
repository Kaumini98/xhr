"""Lets the model use the HR tools while it answers one message (T2.7).

One step is one call to the model. If the model asks for tools, each one is run with `run` (which
calls `run_tool`, so the session decides whose data it is), the results are added to the
conversation, and the model is asked again. After MAX_STEPS calls it stops.

Logging rule: only step counts and result codes. Never arguments, results or replies.
"""

import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from app.core import replies
from app.core.formats import fact
from app.core.language import Language
from app.core.llm import ChatModel, LLMReply, Message, ToolCall
from app.core.prompts import SystemPrompt
from app.tools.access import TOOL_SPECS, NotVerified
from app.tools.hr import ToolError
from app.tools.schemas import to_model_text

logger = logging.getLogger("app.tools.loop")

MAX_STEPS = 5

# (tool name, arguments as JSON text from the model) -> tool result. Raises ToolError.
RunTool = Callable[[str, str], Awaitable[Any]]
OnReply = Callable[[LLMReply], Awaitable[None]]

# Error code -> what the model should do. In English: the model replies in the worker's language.
HINTS = {
    "invalid_month": "The month must be YYYY-MM, e.g. 2026-11. Work it out from today's date in "
    "your rules. If it is not clear which month the worker means, ask.",
    "invalid_date": "The day must be YYYY-MM-DD, e.g. 2026-12-18. Work it out from today's date "
    "in your rules. If it is not clear which day the worker means, ask.",
    "not_available": "There is no record for this yet. Say so. Do not guess any number. The "
    "worker can ask the HR office.",
    # T2.7c. The facts next to the hint have the day or the months.
    "no_record_day": "There is no attendance record for this day. Say so kindly: this is normal "
    "for a weekend or a day off. Never say the worker was absent. If they think it is wrong, they "
    "can ask the HR office.",
    "payslip_not_ready": "This payslip is not published yet. Say so, and ask if the worker wants "
    "the payslip of offer_month. Do not show it before they say yes.",
    "data_mismatch": "The deductions on this payslip do not add up. Do not explain them and give "
    "no amounts. Say that the HR office must check this payslip.",
    "bad_arguments": "Use only the arguments in the tool list. The tools answer only about the "
    "worker who is logged in, never about another person.",
    "unknown_tool": "There is no such tool. Use only the tools in the list.",
}
OTHER_HINT = "The tool could not answer. Do not guess. The worker can ask the HR office."


# Sent after the tool results, so it is the last thing the model reads (T2.7b). The results are
# English JSON, and without this the model tended to answer in English.
REMINDER = (
    "Write your reply in {language}, even though the tool results are in English. "
    "Singlish means Sinhala written in English letters."
)


# repr=False: the data and the text have pay amounts. Never log them.
@dataclass(frozen=True)
class ToolResult:
    name: str
    data: Any = field(repr=False)  # the tool's answer; for an error its facts, or None
    error: str | None  # the error code, or None
    text: str = field(repr=False)  # exactly what the model saw


@dataclass(frozen=True)
class Turn:
    reply: str | None = field(repr=False)  # None: the model still wanted tools after MAX_STEPS
    results: list[ToolResult]


async def _result(run: RunTool, call: ToolCall, language: Language) -> ToolResult:
    """The tool's answer, or the error code with a hint for the model. Both are shown in the
    worker's language (T2.9): "LKR 2,000.00", "December 2026"."""
    try:
        data = await run(call.name, call.arguments)
        return ToolResult(call.name, data, None, to_model_text(data, language))
    except NotVerified:
        raise  # the login ran out: no reply from the model can help
    except ToolError as error:
        logger.info("tool refused code=%s", error.code)
        facts = {key: fact(key, value, language) for key, value in error.facts.items()}
        hint = HINTS.get(error.code, OTHER_HINT)
        # ensure_ascii=False: "ස" would put digits that are not in the data into the text.
        text = json.dumps({"error": error.code, "hint": hint, **facts}, ensure_ascii=False)
        return ToolResult(call.name, facts or None, error.code, text)


async def run_turn(
    model: ChatModel,
    prompt: SystemPrompt,
    messages: list[Message],
    run: RunTool,
    on_reply: OnReply,
    language: Language,
) -> Turn:
    """The model's final reply and the tool results it saw, in the worker's `language`.

    Raises LLMError if the model fails, and NotVerified if the login ran out.
    """
    messages = list(messages)  # tool messages are only for this turn, never remembered
    results: list[ToolResult] = []
    name = replies.NAMES[language]
    reminder: Message = {"role": "system", "content": REMINDER.format(language=name)}
    for step in range(1, MAX_STEPS + 1):
        reply = await model.chat(messages, TOOL_SPECS, prompt=prompt)
        await on_reply(reply)  # every call costs money, also one that asks for tools
        if not reply.tool_calls:
            logger.info("tools done steps=%d", step)
            return Turn(reply.content, results)
        if messages[-1] == reminder:
            messages.pop()  # one reminder, always at the end
        messages.append(reply.as_message())
        for call in reply.tool_calls:
            result = await _result(run, call, language)
            results.append(result)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result.text})
        messages.append(reminder)
    logger.warning("tools stopped steps=%d", MAX_STEPS)
    return Turn(None, results)
