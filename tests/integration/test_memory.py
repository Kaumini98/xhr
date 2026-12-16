"""P1-U4: memory keeps the last turns and expires. Uses a throwaway Valkey, because the
expiry is Valkey's work."""

import asyncio
from collections.abc import Awaitable, Callable

from fastapi.testclient import TestClient
from redis import Redis
from redis.asyncio import Redis as AsyncRedis

from app.admin import run as admin
from app.core.config import Settings
from app.core.memory import MAX_TURNS, ConversationMemory
from tests.conftest import FakeClock


def with_memory(
    db: Settings, clock: FakeClock, steps: Callable[[ConversationMemory], Awaitable[None]]
) -> None:
    async def run() -> None:
        async with AsyncRedis.from_url(db.redis_url.get_secret_value()) as redis:
            await steps(ConversationMemory(redis, clock))

    asyncio.run(run())


def test_P1_U4_keeps_only_the_last_turns(db: Settings, clock: FakeClock) -> None:
    async def steps(memory: ConversationMemory) -> None:
        for n in range(1, MAX_TURNS + 3):
            await memory.add("EMP0001", f"message {n}", f"reply {n}")
        expected = []
        for n in range(3, MAX_TURNS + 3):  # 1 and 2 are forgotten
            expected.append({"role": "user", "content": f"message {n}"})
            expected.append({"role": "assistant", "content": f"reply {n}"})
        assert await memory.history("EMP0001") == expected

    with_memory(db, clock, steps)


def test_P1_U4_expires_30_minutes_after_the_last_message(db: Settings, clock: FakeClock) -> None:
    async def steps(memory: ConversationMemory) -> None:
        await memory.add("EMP0001", "one", "1")
        clock.move(minutes=20)
        await memory.add("EMP0001", "two", "2")  # the 30 minutes start again
        clock.move(minutes=29, seconds=59)
        assert len(await memory.history("EMP0001")) == 4
        clock.move(seconds=1)
        assert await memory.history("EMP0001") == []

    with_memory(db, clock, steps)
    # The private text is really deleted, not only hidden.
    with Redis.from_url(db.redis_url.get_secret_value()) as redis:
        assert 1790 <= redis.ttl("memory:EMP0001") <= 1800


def test_T1_6_pin_reset_clears_memory(logged_in: TestClient, db: Settings) -> None:
    logged_in.post("/api/v1/chat", json={"message": "hello"})
    with Redis.from_url(db.redis_url.get_secret_value()) as redis:
        assert redis.exists("memory:EMP0001")
        asyncio.run(admin(db, "reset-pin", "EMP0001"))
        assert not redis.exists("memory:EMP0001")
