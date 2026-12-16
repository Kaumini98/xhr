"""Rate limits, counted in Valkey (T1.7, decision 0007).

Each caller has a counter per endpoint. It starts at the first request and Valkey deletes it
after a minute. Over the limit, the caller gets a polite 429 error.

    @router.post("/login", dependencies=[limit_by_ip("login")])

Logging rule: only the endpoint's name. Never the IP address or employee ID.
"""

import logging
from datetime import timedelta
from typing import Any

from fastapi import Depends, HTTPException, Request
from redis.asyncio import Redis

from app.core.config import Settings

logger = logging.getLogger("app.rate_limit")

WINDOW = timedelta(minutes=1)
TOO_MANY_MESSAGES = "You are sending messages very quickly. Please wait a minute and try again."
TOO_MANY_TRIES = "Too many tries. Please wait a minute and try again."


class RateLimiter:
    def __init__(self, redis: Redis, settings: Settings) -> None:
        self._redis = redis
        self._settings = settings

    async def _count(self, name: str, caller: str, limit: int, message: str) -> None:
        key = f"rate:{name}:{caller}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            # nx: only when the counter is new, so more requests do not make the wait longer.
            pipe.expire(key, WINDOW, nx=True)
            pipe.ttl(key)
            count, _, seconds_left = await pipe.execute()
        if count > limit:
            logger.info("rate limited endpoint=%s", name)
            raise HTTPException(429, message, headers={"Retry-After": str(max(seconds_left, 1))})

    async def count_chat(self, employee_id: str) -> None:
        """Count one chat message. Raises a 429 error over the limit."""
        limit = self._settings.chat_limit_per_minute
        await self._count("chat", employee_id, limit, TOO_MANY_MESSAGES)

    async def count_ip(self, endpoint: str, ip: str) -> None:
        """Count one request to a public endpoint. Raises a 429 error over the limit."""
        await self._count(endpoint, ip, self._settings.ip_limit_per_minute, TOO_MANY_TRIES)


def limit_by_ip(endpoint: str) -> Any:
    """For endpoints that work without a login. Each endpoint has its own counter."""

    async def check(request: Request) -> None:
        # Not the X-Forwarded-For header: a caller can write anything there.
        ip = request.client.host if request.client else "unknown"
        await request.app.state.limiter.count_ip(endpoint, ip)

    return Depends(check)
