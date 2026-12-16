"""Answers one chat message: a command ("reset", "help") or a reply from the model (T1.6).

Logging rule: only the kind of message and counts. Never the message or the reply.
"""

import logging

from fastapi import HTTPException

from app.core.llm import ChatModel, LLMError
from app.core.memory import ConversationMemory
from app.core.prompts import SYSTEM_PROMPT

logger = logging.getLogger("app.chat")

RESET_REPLY = "Done. I have forgotten our conversation."
# Keep this true: list only what XHR can do today.
HELP_REPLY = (
    "I am XHR, your HR assistant. You can chat with me, and I remember the last part of our "
    "conversation for a short time. I cannot check your pay, leave or other HR records yet. "
    'Type "reset" to make me forget our conversation, or "help" to see this message.'
)
NO_ANSWER = "Sorry, I cannot answer right now. Please try again in a moment."


async def answer(
    model: ChatModel, memory: ConversationMemory, employee_id: str, message: str
) -> str:
    """Reply to a logged-in worker. `employee_id` must come from their session."""
    # A command is the whole message, so "how do I reset my PIN?" still goes to the model.
    command = message.strip().lower()
    if command == "reset":
        await memory.clear(employee_id)
        logger.info("chat kind=reset")
        return RESET_REPLY
    if command == "help":
        logger.info("chat kind=help")
        return HELP_REPLY

    history = await memory.history(employee_id)
    try:
        messages = [*history, {"role": "user", "content": message}]
        reply = (await model.chat(messages, prompt=SYSTEM_PROMPT)).content
        if not reply.strip():
            raise LLMError("empty_reply")
    except LLMError as error:
        logger.warning("chat kind=failed reason=%s", error.reason)
        raise HTTPException(503, NO_ANSWER) from None
    await memory.add(employee_id, message, reply)
    logger.info("chat kind=message remembered_turns=%d", len(history) // 2)
    return reply
