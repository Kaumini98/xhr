"""Login sessions, stored in Valkey for 15 minutes (T1.4, decision 0006).

The browser holds a long random token. Valkey holds only its SHA-256 fingerprint, so someone
who can read Valkey still cannot use a session. Never log a token.
"""

import hashlib
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from redis.asyncio import Redis

from app.core.clock import Clock

SESSION_TIME = timedelta(minutes=15)


@dataclass(frozen=True)
class Session:
    employee_id: str
    expires_at: datetime
    ref: str  # names the session in the logs, without saying whose it is
    pin_verified: bool = False  # only true after a correct PIN; without it, no HR data (T2.6)


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _ref(token: str) -> str:
    """Too short to find the session with, and the token cannot be worked out from it."""
    return _fingerprint(token)[:8]


def _key(token: str) -> str:
    return "session:" + _fingerprint(token)


def _list_key(employee_id: str) -> str:
    """Where we remember which sessions belong to one employee, to end them all at once."""
    return f"sessions-of:{employee_id}"


class SessionStore:
    def __init__(self, redis: Redis, clock: Clock) -> None:
        self._redis = redis
        self._clock = clock

    async def start(self, employee_id: str, *, pin_verified: bool) -> tuple[str, Session]:
        """Create a session. Returns the token (for the browser only) and the session."""
        token = secrets.token_urlsafe(32)
        session = Session(employee_id, self._clock() + SESSION_TIME, _ref(token), pin_verified)
        value = {
            "employee_id": employee_id,
            "expires_at": session.expires_at.isoformat(),
            "verified": pin_verified,
        }
        async with self._redis.pipeline(transaction=True) as pipe:
            # Valkey deletes the keys by itself after 15 minutes.
            pipe.set(_key(token), json.dumps(value), ex=SESSION_TIME)
            pipe.sadd(_list_key(employee_id), _key(token))
            pipe.expire(_list_key(employee_id), SESSION_TIME)
            await pipe.execute()
        return token, session

    async def find(self, token: str) -> Session | None:
        """The session of this token, or None if there is none or its time is over."""
        stored = await self._redis.get(_key(token))
        if stored is None:
            return None
        value = json.loads(stored)
        expires_at = datetime.fromisoformat(value["expires_at"])
        # "is True": a missing or strange value counts as not verified.
        verified = value.get("verified") is True
        session = Session(value["employee_id"], expires_at, _ref(token), verified)
        return session if self._clock() < session.expires_at else None

    async def add_cost(self, session: Session, cost_lkr: Decimal) -> float:
        """Add the cost of one model call. Returns the session's total in LKR until now."""
        key = f"session-cost:{session.ref}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.incrbyfloat(key, float(cost_lkr))
            pipe.expire(key, SESSION_TIME)
            total, _ = await pipe.execute()
        return float(total)

    async def end(self, token: str) -> None:
        """Log out: the token stops working at once."""
        await self._redis.delete(_key(token))

    async def end_all(self, employee_id: str) -> None:
        """End every session of one employee."""
        keys = await self._redis.smembers(_list_key(employee_id))
        await self._redis.delete(_list_key(employee_id), *keys)
