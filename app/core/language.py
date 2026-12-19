"""Which language does the worker use? Sinhala, Tamil, English or Singlish (T1.5, decision 0009).

Singlish is Sinhala written in English letters: "mage padiya kiyada?" (How much is my pay?)
Everything happens here, without the model. Never log a worker's language with their employee ID:
it can hint at their community.
"""

import re
from typing import Literal, cast, get_args

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.llm import Message
from app.core.models import User

Language = Literal["sinhala", "tamil", "english", "singlish"]
LANGUAGES: tuple[Language, ...] = get_args(Language)

SINHALA = re.compile(r"[඀-෿]")
TAMIL = re.compile(r"[஀-௿]")
# A word in English letters. "EMP0001" and "2,000k" are not words.
LATIN = re.compile(r"(?<![^\W_])[a-z]+(?![^\W_])")

# Common Singlish words, in the spellings people use. Words that are also English or a common
# name are left out on purpose: me, one, api, wage, dan, hari.
SINGLISH_WORDS = frozenset(
    """
    mata mage oya oyage oyata apita ape eka ekak eke ekata ekek mokak mokakda mokada monawada
    kohomada kiyada keeyada kiyala kiyanna koheda kohenda kawda kauda kawadda kawadada kavadda
    nivadu niwadu nivaadu niwaadu padi padiya padiyen wada wadata vada weda vadata heta ada iye
    nisa naha nehe nathi nathuwa baha behe thiyenawa tiyenawa thiyenne tiyenne puluwan puluwanda
    puluvan puluvanda ona oni denna ganna gaththa karanna karanne karala enna yanna yanne wenna
    balanna balanne innawa inne masa mase masaye peya salli kapala kapuwa sthuthi stuti istuti
    ayubowan ayubovan machan ledak leda asaneepa asanipa udaw udawwak uda hondai hodai kalin
    passe witharai witarai wenath ehema mehema thawama tikak godak
    """.split()
)
SINGLISH_ENDING = re.compile(r"(nawa|nava|nawada|navada|wenne|venne|ganna|karanna)$")

# Used by everybody, so they say nothing about the language.
SHARED_WORDS = frozenset("ok okay yes no hi hello hey bye thanks thank you please help".split())


def detect(text: str) -> Language | None:
    """The language of one message, or None if it is unclear ("ok", "123", "EMP0001")."""
    text = text.lower()
    latin = LATIN.findall(text)
    parts = text.split()
    sinhala = sum(1 for part in parts if SINHALA.search(part))
    tamil = sum(1 for part in parts if TAMIL.search(part))
    # People mix in English words such as "OT" and "leave", so one third is enough.
    own_letters = max(sinhala, tamil)
    if own_letters and own_letters * 2 >= len(latin):
        return "sinhala" if sinhala >= tamil else "tamil"

    singlish = sum(1 for w in latin if w in SINGLISH_WORDS or SINGLISH_ENDING.search(w))
    if singlish and singlish * 4 >= len(latin):
        return "singlish"
    # One word is not enough: it can be a name, or an English word in any conversation.
    return "english" if len([w for w in latin if w not in SHARED_WORDS]) >= 2 else None


def matches(reply: str, language: Language) -> bool:
    """Is the reply written in `language`? A rough check for replies about HR records (T2.7b).

    Replies mix in words such as "OT", "leave" and "LKR", so a Singlish reply only needs one
    Singlish word. A reply without any, like "2026 wage leave balance", is clearly not Singlish.
    """
    text = reply.lower()
    has_sinhala, has_tamil = bool(SINHALA.search(text)), bool(TAMIL.search(text))
    if language == "sinhala":
        return has_sinhala
    if language == "tamil":
        return has_tamil
    if language == "singlish":
        words = LATIN.findall(text)
        singlish = any(w in SINGLISH_WORDS or SINGLISH_ENDING.search(w) for w in words)
        return singlish and not (has_sinhala or has_tamil)
    return detect(reply) in ("english", None)


def reply_language(chosen: Language | None, message: str, history: list[Message]) -> Language:
    """The worker's choice, else this message, else the last clear one before it, else English."""
    if chosen is not None:
        return chosen
    earlier = [turn["content"] for turn in reversed(history) if turn["role"] == "user"]
    for text in [message, *earlier]:
        if found := detect(text):
            return found
    return "english"


async def chosen_language(engine: AsyncEngine, employee_id: str) -> Language | None:
    """The language this worker chose with the "language" command, or None for automatic."""
    async with engine.connect() as conn:
        query = select(User.preferred_language).where(User.employee_id == employee_id)
        return cast(Language | None, await conn.scalar(query))


async def choose_language(engine: AsyncEngine, employee_id: str, language: Language | None) -> None:
    """Save the worker's choice. None means automatic."""
    async with engine.begin() as conn:
        await conn.execute(
            update(User).where(User.employee_id == employee_id).values(preferred_language=language)
        )
