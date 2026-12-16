"""Conversation memory: the last turns of each worker's chat, in Valkey (T1.6, decision 0007).

A turn is one message and its reply. Valkey keeps one list per employee ID. Always take that ID
from the login session, so nobody can reach another worker's memory. Never log a turn.
"""

import json
from datetime import datetime, timedelta

from redis.asyncio import Redis

from app.core.clock import Clock
from app.core.llm import Message

# Every remembered turn is sent to the model again with each message, so more turns cost more.
MAX_TURNS = 10
# Counted from the last message.
MEMORY_TIME = timedelta(minutes=30)


def _key(employee_id: str) -> str:
    return f"memory:{employee_id}"


class ConversationMemory:
    def __init__(self, redis: Redis, clock: Clock) -> None:
        self._redis = redis
        self._clock = clock

    async def history(self, employee_id: str) -> list[Message]:
        """The remembered turns, oldest first, in the form the model expects."""
        turns = [json.loads(t) for t in await self._redis.lrange(_key(employee_id), 0, -1)]
        if not turns or self._clock() >= datetime.fromisoformat(turns[-1]["at"]) + MEMORY_TIME:
            return []
        messages: list[Message] = []
        for turn in turns:
            messages.append({"role": "user", "content": turn["message"]})
            messages.append({"role": "assistant", "content": turn["reply"]})
        return messages

    async def add(self, employee_id: str, message: str, reply: str) -> None:
        """Remember one turn, forget the oldest if there are too many, restart the 30 minutes."""
        turn = {"message": message, "reply": reply, "at": self._clock().isoformat()}
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.rpush(_key(employee_id), json.dumps(turn))
            pipe.ltrim(_key(employee_id), -MAX_TURNS, -1)
            pipe.expire(_key(employee_id), MEMORY_TIME)  # Valkey deletes the list by itself
            await pipe.execute()

    async def clear(self, employee_id: str) -> None:
        """Forget the whole conversation."""
        await self._redis.delete(_key(employee_id))
