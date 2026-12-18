"""Lets the model use the HR tools while it answers one message (T2.7).

One step is one call to the model. If the model asks for tools, each one is run with `run` (which
calls `run_tool`, so the session decides whose data it is), the results are added to the
conversation, and the model is asked again. After MAX_STEPS calls it stops.

Logging rule: only step counts and result codes. Never arguments, results or replies.
"""

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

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
    "data_mismatch": "The deductions on this payslip do not add up. Do not explain them and give "
    "no amounts. Say that the HR office must check this payslip.",
    "bad_arguments": "Use only the arguments in the tool list. The tools answer only about the "
    "worker who is logged in, never about another person.",
    "unknown_tool": "There is no such tool. Use only the tools in the list.",
}
OTHER_HINT = "The tool could not answer. Do not guess. The worker can ask the HR office."


async def _result(run: RunTool, call: ToolCall) -> str:
    """The tool's answer as text for the model, or the error code with a hint."""
    try:
        return to_model_text(await run(call.name, call.arguments))
    except NotVerified:
        raise  # the login ran out: no reply from the model can help
    except ToolError as error:
        logger.info("tool refused code=%s", error.code)
        return json.dumps({"error": error.code, "hint": HINTS.get(error.code, OTHER_HINT)})


async def run_turn(
    model: ChatModel,
    prompt: SystemPrompt,
    messages: list[Message],
    run: RunTool,
    on_reply: OnReply,
) -> str | None:
    """The model's final reply, or None if it still wanted tools after MAX_STEPS calls.

    Raises LLMError if the model fails, and NotVerified if the login ran out.
    """
    messages = list(messages)  # tool messages are only for this turn, never remembered
    for step in range(1, MAX_STEPS + 1):
        reply = await model.chat(messages, TOOL_SPECS, prompt=prompt)
        await on_reply(reply)  # every call costs money, also one that asks for tools
        if not reply.tool_calls:
            logger.info("tools done steps=%d", step)
            return reply.content
        messages.append(reply.as_message())
        for call in reply.tool_calls:
            content = await _result(run, call)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": content})
    logger.warning("tools stopped steps=%d", MAX_STEPS)
    return None
