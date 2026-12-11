"""P0-I2: /health turns unhealthy when Postgres or Redis is stopped.

Starts a real, throwaway PostgreSQL 16 and Redis 7 with testcontainers (needs Docker),
checks /health is 200, stops one of them, then checks /health is 503.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

from app.core.config import Settings, get_settings
from app.main import app


@pytest.fixture
def postgres() -> Iterator[PostgresContainer]:
    # Synthetic credentials for a throwaway container.
    with PostgresContainer("postgres:16", username="xhr", password="test-only", dbname="xhr") as pg:
        yield pg


@pytest.fixture
def redis() -> Iterator[RedisContainer]:
    with RedisContainer("redis:7") as r:
        yield r


@pytest.fixture
def client(postgres: PostgresContainer, redis: RedisContainer) -> Iterator[TestClient]:
    redis_host = redis.get_container_host_ip()
    redis_port = redis.get_exposed_port(6379)
    settings = Settings(
        database_url=SecretStr(postgres.get_connection_url(driver=None)),
        redis_url=SecretStr(f"redis://{redis_host}:{redis_port}/0"),
        health_timeout_seconds=2.0,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_P0_I2_health_unhealthy_when_postgres_stopped(
    client: TestClient, postgres: PostgresContainer
) -> None:
    before = client.get("/health")
    assert before.status_code == 200
    assert before.json()["checks"] == {"postgres": "ok", "redis": "ok"}

    postgres.get_wrapped_container().stop()

    after = client.get("/health")
    assert after.status_code == 503
    assert after.json() == {"status": "unhealthy", "checks": {"postgres": "down", "redis": "ok"}}


def test_P0_I2_health_unhealthy_when_redis_stopped(
    client: TestClient, redis: RedisContainer
) -> None:
    before = client.get("/health")
    assert before.status_code == 200
    assert before.json()["checks"] == {"postgres": "ok", "redis": "ok"}

    redis.get_wrapped_container().stop()

    after = client.get("/health")
    assert after.status_code == 503
    assert after.json() == {"status": "unhealthy", "checks": {"postgres": "ok", "redis": "down"}}
