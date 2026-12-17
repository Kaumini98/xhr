"""Admin commands for accounts (T1.4). Run them with `make`, while the stack is running:

    make unlock ID=EMP0001      remove the lock after too many wrong PINs
    make reset-pin ID=EMP0001   remove a forgotten PIN; the worker then sets a new one

Check who is asking first: after a reset, the Employee ID and phone number are enough to
choose a new PIN.
"""

import argparse
import asyncio

from redis.asyncio import Redis

from app.core.clock import utc_now
from app.core.config import Settings, get_settings
from app.core.db import create_engine
from app.core.memory import ConversationMemory
from app.core.pin import clear_lock
from app.core.registration import RegistrationRefused
from app.core.sessions import SessionStore


async def run(settings: Settings, action: str, employee_id: str) -> str:
    """Do one admin action and return the message to show."""
    engine = create_engine(settings)
    redis = Redis.from_url(settings.redis_url.get_secret_value())
    try:
        reset = action == "reset-pin"
        employee_id = await clear_lock(engine, employee_id, remove_pin=reset)
        if not reset:
            return "Done: the account is unlocked."
        await SessionStore(redis, utc_now).end_all(employee_id)
        await ConversationMemory(redis, utc_now).clear(employee_id)
        return "Done: the PIN is removed. The worker can now set a new one on the login page."
    except RegistrationRefused:
        raise SystemExit("No XHR account has this Employee ID.") from None
    finally:
        await redis.aclose()
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Admin commands for XHR accounts")
    parser.add_argument("action", choices=["unlock", "reset-pin"])
    parser.add_argument("employee_id")
    args = parser.parse_args()
    print(asyncio.run(run(get_settings(), args.action, args.employee_id)))
