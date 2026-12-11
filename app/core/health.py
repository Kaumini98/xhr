"""Dependency checks used by GET /health.

Each check only asks "are you there?" (Postgres: SELECT 1, Redis: PING).
Nothing is created or changed. Errors are logged by type only, because the
full error message may contain the connection URL and password.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Literal

import asyncpg
from redis.asyncio import Redis

from app.core.config import Settings

logger = logging.getLogger(__name__)

Status = Literal["ok", "down"]
Check = Callable[[Settings], Awaitable[None]]


async def check_postgres(settings: Settings) -> None:
    """Raise an error if PostgreSQL cannot answer `SELECT 1`."""
    conn = await asyncpg.connect(
        settings.database_url.get_secret_value(),
        timeout=settings.health_timeout_seconds,
    )
    try:
        await conn.fetchval("SELECT 1")
    finally:
        await conn.close()


async def check_redis(settings: Settings) -> None:
    """Raise an error if Redis cannot answer `PING`."""
    client = Redis.from_url(
        settings.redis_url.get_secret_value(),
        socket_connect_timeout=settings.health_timeout_seconds,
        socket_timeout=settings.health_timeout_seconds,
    )
    try:
        await client.ping()
    finally:
        await client.aclose()


CHECKS: dict[str, Check] = {"postgres": check_postgres, "redis": check_redis}


async def _run_one(name: str, check: Check, settings: Settings) -> Status:
    try:
        await asyncio.wait_for(check(settings), timeout=settings.health_timeout_seconds + 1)
    except Exception as exc:  # any failure means "down"
        logger.warning("health check failed: %s (%s)", name, type(exc).__name__)
        return "down"
    return "ok"


async def run_checks(
    settings: Settings, checks: dict[str, Check] | None = None
) -> dict[str, Status]:
    """Run all checks at the same time and return {"postgres": "ok", "redis": "down", ...}."""
    checks = CHECKS if checks is None else checks
    results = await asyncio.gather(*(_run_one(n, c, settings) for n, c in checks.items()))
    return dict(zip(checks, results, strict=True))
