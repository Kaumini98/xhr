"""Answers one chat message: a command ("reset", "help", "language") or a reply from the model.

T1.6: commands and memory. T1.5: replies in the worker's language. T2.7: the HR tools.
T2.7b: a reply about HR records must have only numbers from the tools, in the right language.
T2.8: a payslip question also returns a payslip card, built from the tool data only.
Logging rule: only the kind of message and counts. Never the message, the reply or the language.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import date

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core import replies
from app.core.clock import Clock, today
from app.core.language import (
    LANGUAGES,
    Language,
    choose_language,
    chosen_language,
    matches,
    reply_language,
)
from app.core.llm import ChatModel, LLMError, LLMReply
from app.core.memory import ConversationMemory
from app.core.number_check import allowed_numbers, numbers_match
from app.core.payslip_card import PayslipCard, build_card
from app.core.prompts import SYSTEM_PROMPT
from app.core.safe_reply import safe_reply
from app.core.sessions import Session, SessionStore
from app.core.tool_loop import Turn, run_turn
from app.tools.access import NotVerified, run_tool

logger = logging.getLogger("app.chat")

# What can follow "language": the English name, or the language's own name.
CHOICES: dict[str, Language | None] = {
    "auto": None,
    **{language: language for language in LANGUAGES},
    **{replies.NAMES[language].lower(): language for language in LANGUAGES},
}


async def _language_command(
    engine: AsyncEngine, employee_id: str, typed: str, chosen: Language | None, now: Language
) -> str:
    """Save the typed choice, or show the menu. `now` is the language used until now."""
    if typed not in CHOICES:
        current = replies.NAMES[chosen] if chosen else "auto"
        return replies.LANGUAGE_MENU[now].format(current=current, options=replies.OPTIONS)
    choice = CHOICES[typed]
    await choose_language(engine, employee_id, choice)
    return replies.LANGUAGE_SET[choice] if choice else replies.LANGUAGE_AUTO[now]


async def _log_cost(sessions: SessionStore, session: Session, reply: LLMReply) -> None:
    """Log what this session has cost until now, so its last line has the total."""
    total = "unknown"
    if reply.cost_lkr is not None:
        total = f"{await sessions.add_cost(session, reply.cost_lkr):.4f}"
    logger.info("chat cost session=%s session_cost_lkr=%s", session.ref, total)


def _checked(turn: Turn, language: Language, day: date) -> str:
    """The model's reply, or the safe reply if it used tools and a check fails (T2.7b)."""
    assert turn.reply is not None
    if not turn.results:
        return turn.reply  # no HR records in this turn, e.g. "hi"
    # The facts of an error count too (T2.7c), e.g. the month to offer; its hint never does.
    texts = [
        r.text if r.error is None else json.dumps(r.data, ensure_ascii=False)
        for r in turn.results
        if r.data
    ]
    allowed = allowed_numbers(texts, day)
    if not numbers_match(turn.reply, allowed):
        reason = "numbers"
    elif not matches(turn.reply, language):
        reason = "language"
    else:
        return turn.reply
    logger.info("chat kind=safe_reply reason=%s", reason)
    return safe_reply(language, turn.results)


@dataclass(frozen=True)
class Answer:
    reply: str = field(repr=False)
    payslip: PayslipCard | None = field(default=None, repr=False)  # T2.8


def _card(turn: Turn, language: Language) -> PayslipCard | None:
    """The card of the last payslip that a tool returned in this turn, or None (T2.8)."""
    found = [r.data for r in turn.results if r.name == "get_payslip" and r.error is None]
    return build_card(found[-1], language) if found else None


async def answer(
    engine: AsyncEngine,
    clock: Clock,
    model: ChatModel,
    memory: ConversationMemory,
    sessions: SessionStore,
    session: Session,
    message: str,
) -> Answer:
    """Reply to the worker who is logged in with `session`."""
    employee_id = session.employee_id
    history = await memory.history(employee_id)
    chosen = await chosen_language(engine, employee_id)
    # A command is the whole message, so "how do I reset my PIN?" still goes to the model.
    words = message.lower().split()
    is_language_command = words[:1] == ["language"] and len(words) <= 2
    # The words of a command are English, so they do not show which language the worker uses.
    is_command = is_language_command or words in (["reset"], ["help"])
    language = reply_language(chosen, "" if is_command else message, history)

    if is_language_command:
        logger.info("chat kind=language")
        return Answer(await _language_command(engine, employee_id, words[-1], chosen, language))
    if words == ["reset"]:
        await memory.clear(employee_id)
        logger.info("chat kind=reset")
        return Answer(replies.RESET[language])
    if words == ["help"]:
        logger.info("chat kind=help")
        return Answer(replies.HELP[language])

    prompt = SYSTEM_PROMPT.in_language(replies.NAMES[language]).on_day(today(clock))

    async def run(name: str, arguments: str) -> object:
        # The only way to a tool: run_tool takes the employee ID from the session.
        return await run_tool(engine, clock, session, name, arguments)

    async def log_cost(result: LLMReply) -> None:
        await _log_cost(sessions, session, result)  # an empty reply costs money too

    try:
        messages = [*history, {"role": "user", "content": message}]
        turn = await run_turn(model, prompt, messages, run, log_cost, language)
        if turn.reply is None:
            logger.info("chat kind=too_many_steps")
            # Not remembered, and no card: nothing was answered.
            return Answer(replies.TOO_MANY_STEPS[language])
        if not turn.reply.strip():
            raise LLMError("empty_reply")
        reply = _checked(turn, language, today(clock))
    except LLMError as error:
        logger.warning("chat kind=failed reason=%s", error.reason)
        raise HTTPException(503, replies.NO_ANSWER[language]) from None
    except NotVerified:
        raise HTTPException(401, "Please log in with your PIN.") from None
    await memory.add(employee_id, message, reply)
    logger.info("chat kind=message remembered_turns=%d", len(history) // 2)
    return Answer(reply, _card(turn, language))
