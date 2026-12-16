"""P1-I3: chat message 21 inside a minute is refused politely. T1.7: limits per IP address."""

import logging

import httpx
import pytest
from fastapi.testclient import TestClient
from redis import Redis

from app.core.config import Settings
from app.core.rate_limit import TOO_MANY_MESSAGES, TOO_MANY_TRIES
from tests.conftest import add_account, log_in, use_fake_llm


def say(client: TestClient, message: str = "hello") -> httpx.Response:
    return client.post("/api/v1/chat", json={"message": message})


def test_P1_I3_message_21_gets_a_polite_reply(logged_in: TestClient, db: Settings) -> None:
    add_account(logged_in, 2)
    fake = use_fake_llm(logged_in, ["ok"] * 21)
    assert [say(logged_in).status_code for _ in range(20)] == [200] * 20

    refused = say(logged_in)

    assert refused.status_code == 429
    assert refused.json()["error"]["message"] == TOO_MANY_MESSAGES
    assert 1 <= int(refused.headers["retry-after"]) <= 60
    assert say(logged_in, "help").status_code == 429  # commands count too
    assert len(fake.calls) == 20  # a refused message costs nothing

    log_in(logged_in, 2)  # same IP address, another worker
    assert say(logged_in).status_code == 200

    log_in(logged_in, 1)  # a new login does not give new messages
    assert say(logged_in).status_code == 429
    with Redis.from_url(db.redis_url.get_secret_value()) as redis:
        assert 1 <= redis.ttl("rate:chat:EMP0001") <= 60  # Valkey will delete the counter
        redis.delete("rate:chat:EMP0001")  # the minute is over
    use_fake_llm(logged_in, ["ok"])
    assert say(logged_in).status_code == 200


# The PIN, phone and ID are wrong on purpose: wrong tries are what we want to slow down.
@pytest.mark.parametrize("endpoint", ["login", "register", "pin"])
def test_T1_7_public_endpoints_are_limited_by_ip(
    seeded_client: TestClient, caplog: pytest.LogCaptureFixture, endpoint: str
) -> None:
    caplog.set_level(logging.INFO)

    def attempt(number: int) -> httpx.Response:
        # A made-up forwarding header must not give a new counter.
        headers = {"X-Forwarded-For": f"203.0.113.{number}"}
        body = {"employee_id": f"EMP9{number:03d}", "phone": "0000000001", "pin": "2580"}
        return seeded_client.post(f"/api/v1/{endpoint}", json=body, headers=headers)

    first_ten = [attempt(number).status_code for number in range(10)]
    refused = attempt(10)

    assert 429 not in first_ten
    assert refused.status_code == 429
    assert refused.json()["error"]["message"] == TOO_MANY_TRIES
    assert f"rate limited endpoint={endpoint}" in caplog.text
    # Looking up an ID has its own counter.
    assert seeded_client.get("/api/v1/employees/EMP0001/lookup").status_code == 200
