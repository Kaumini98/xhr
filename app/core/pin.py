"""PINs (T1.4, decision 0006): the rules, the hash, and the lock after 3 wrong tries.

The PIN itself is never stored, only an Argon2id hash. Logging rule: only the result code.
"""

import asyncio
import logging
import re
from datetime import datetime, timedelta
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.core.audit import Action, record
from app.core.clock import Clock
from app.core.models import User
from app.core.registration import RegistrationRefused, clean_phone, id_or_blank

logger = logging.getLogger("app.auth")

MAX_WRONG_PINS = 3
LOCK_TIME = timedelta(minutes=30)
RUNS = "0123456789 9876543210"  # 1234 and 4321 are both pieces of this text

# Result code -> HTTP status and the message the worker sees.
REFUSALS = {
    "bad_pin": (422, "Your PIN must be exactly 4 digits."),
    "easy_pin": (422, "This PIN is too easy to guess. Please choose another one."),
    "no_account": (
        403,
        "We could not find an account with this Employee ID and phone number. "
        "Register first, or contact HR.",
    ),
    "pin_exists": (
        409,
        "This account already has a PIN. Log in, or contact HR if you forgot it.",
    ),
    # The same answer for a wrong PIN, an unknown ID and an account without a PIN, so a
    # stranger cannot find out who is registered.
    "wrong_pin": (
        401,
        "Employee ID or PIN is wrong. After 3 wrong PINs the account is locked for 30 minutes.",
    ),
    "locked": (
        423,
        "Too many wrong PINs. This account is locked for 30 minutes. "
        "Try again later, or contact HR to unlock it.",
    ),
}


class PinRefused(HTTPException):
    """A PIN rule said no. The API turns this into the usual JSON error."""

    def __init__(self, result: str) -> None:
        status, message = REFUSALS[result]
        super().__init__(status_code=status, detail=message)
        self.result = result


# --- The hash -----------------------------------------------------------------

_hasher = PasswordHasher()  # Argon2id, with a random salt for every PIN


def hash_pin(pin: str) -> str:
    """The text we store instead of the PIN. Slow on purpose: it slows down guessing."""
    return _hasher.hash(pin)


def verify_pin(pin_hash: str, pin: str) -> bool:
    """Is this the PIN that the hash was made from?"""
    try:
        return _hasher.verify(pin_hash, pin)
    except VerifyMismatchError:
        return False


@lru_cache
def _nobodys_hash() -> str:
    """Checked when there is no account, so that answer takes as long as a wrong PIN."""
    return hash_pin("no account")


# --- The rules ----------------------------------------------------------------


def check_new_pin(pin: str) -> None:
    """Refuse a PIN that is not 4 digits, or is one of the first an attacker would try."""
    if not re.fullmatch(r"[0-9]{4}", pin):
        raise PinRefused("bad_pin")
    if len(set(pin)) == 1 or pin in RUNS:
        raise PinRefused("easy_pin")


def is_locked(locked_until: datetime | None, now: datetime) -> bool:
    return locked_until is not None and now < locked_until


def after_try(
    correct: bool, wrong_before: int, locked_until: datetime | None, now: datetime
) -> tuple[int, datetime | None]:
    """The new (wrong PIN count, locked until) after a try on an account that is not locked."""
    if correct:
        return 0, None
    # A lock that has ended gives 3 new tries.
    wrong = 1 if locked_until is not None else wrong_before + 1
    return wrong, now + LOCK_TIME if wrong >= MAX_WRONG_PINS else None


# --- Set and check, in the database -------------------------------------------


async def _set_pin(engine: AsyncEngine, typed_id: str, typed_phone: str, pin: str) -> None:
    check_new_pin(pin)
    phone = clean_phone(typed_phone)
    employee_id = id_or_blank(typed_id)
    account = (User.employee_id == employee_id, User.phone_number == phone)
    async with engine.begin() as conn:
        row = (await conn.execute(select(User.pin_hash).where(*account))).one_or_none()
        if row is None:
            raise PinRefused("no_account")
        if row.pin_hash is None:
            pin_hash = await asyncio.to_thread(hash_pin, pin)
            # "pin_hash IS NULL" again: of two requests at the same moment, only one wins.
            saved = await conn.scalar(
                update(User)
                .where(*account, User.pin_hash.is_(None))
                .values(pin_hash=pin_hash, failed_pin_attempts=0, locked_until=None)
                .returning(User.id)
            )
            if saved is not None:
                await record(conn, "set_pin", "ok", employee_id)
                return
        raise PinRefused("pin_exists")


async def set_pin(engine: AsyncEngine, employee_id: str, phone: str, pin: str) -> None:
    """Give an account its first PIN. The phone number must be the account's."""
    try:
        await _set_pin(engine, employee_id, phone, pin)
    except (PinRefused, RegistrationRefused) as refused:
        logger.info("set_pin result=%s", refused.result)
        # A new transaction, because the refusal has just undone the first one.
        async with engine.begin() as conn:
            await record(conn, "set_pin", refused.result, id_or_blank(employee_id))
        raise
    logger.info("set_pin result=ok")


async def _try_pin(conn: AsyncConnection, clock: Clock, employee_id: str, pin: str) -> str:
    """Check one PIN, update the wrong-PIN count, and return the result code."""
    # FOR UPDATE makes other tries on this account wait, so many guesses sent at the same
    # moment are still counted one by one.
    row = (
        await conn.execute(
            select(User.pin_hash, User.failed_pin_attempts, User.locked_until)
            .where(User.employee_id == employee_id)
            .with_for_update()
        )
    ).one_or_none()
    if row is None or row.pin_hash is None:
        await asyncio.to_thread(verify_pin, _nobodys_hash(), pin)
        return "wrong_pin"
    now = clock()
    if is_locked(row.locked_until, now):
        return "locked"

    # In a thread, because the slow check would otherwise stop every other request.
    correct = await asyncio.to_thread(verify_pin, row.pin_hash, pin)
    wrong, locked_until = after_try(correct, row.failed_pin_attempts, row.locked_until, now)
    await conn.execute(
        update(User)
        .where(User.employee_id == employee_id)
        .values(failed_pin_attempts=wrong, locked_until=locked_until)
    )
    if correct:
        return "ok"
    if locked_until is None:
        return "wrong_pin"
    await record(conn, "lockout", "ok", employee_id)  # only for the try that starts the lock
    return "locked"


async def check_login(engine: AsyncEngine, clock: Clock, typed_id: str, pin: str) -> str:
    """Return the employee ID if the PIN is right, or raise PinRefused."""
    employee_id = id_or_blank(typed_id)
    async with engine.begin() as conn:
        result = await _try_pin(conn, clock, employee_id, pin)
        await record(conn, "login", result, employee_id)
    # Raised only here, after the new count and the audit row are saved.
    logger.info("login result=%s", result)
    if result != "ok":
        raise PinRefused(result)
    return employee_id


# --- For the admin commands ---------------------------------------------------


async def clear_lock(engine: AsyncEngine, typed_id: str, remove_pin: bool = False) -> str:
    """Remove the lock, and the PIN too if asked. Returns the employee ID."""
    employee_id = id_or_blank(typed_id)
    changes: dict[str, object] = {"failed_pin_attempts": 0, "locked_until": None}
    if remove_pin:
        changes["pin_hash"] = None
    async with engine.begin() as conn:
        found = await conn.scalar(
            update(User).where(User.employee_id == employee_id).values(**changes).returning(User.id)
        )
        action: Action = "reset_pin" if remove_pin else "unlock"
        outcome = "unknown_id" if found is None else "ok"
        await record(conn, action, outcome, employee_id, actor="admin")
    if found is None:
        raise RegistrationRefused("unknown_id")
    return employee_id
