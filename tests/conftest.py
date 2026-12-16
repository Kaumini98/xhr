"""Shared test fixtures."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, SecretStr
from redis import Redis
from sqlalchemy import text
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.valkey import ValkeyContainer

from app.core.config import Settings
from app.core.db import create_engine
from app.main import create_app
from tools.seed_employees import seed

ROOT = Path(__file__).parents[1]
# The same image as the "redis" service in docker-compose.yml.
VALKEY_IMAGE = "valkey/valkey:8.1.13"
WEB_ORIGIN = "http://localhost:5173"
MAX_BYTES = 1024
# Synthetic personal data: must never appear in logs.
PHONE = "0771234567"
SECRET_TEXT = "synthetic private message"


class EchoIn(BaseModel):
    message: str = Field(min_length=1, max_length=50)


def build_test_app() -> FastAPI:
    """The real app with test settings (not your .env) and test-only routes."""
    settings = Settings(_env_file=None, web_origin=WEB_ORIGIN, max_request_bytes=MAX_BYTES)
    app = create_app(settings)

    async def echo(body: EchoIn) -> dict[str, str]:
        return {"message": body.message}

    async def crash() -> None:
        raise RuntimeError(f"boom for {PHONE}: {SECRET_TEXT}")

    app.add_api_route("/test/echo", echo, methods=["POST"])
    app.add_api_route("/test/crash", crash, methods=["GET"])
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(build_test_app())


@pytest.fixture(autouse=True)
def no_real_llm_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any test that tries to reach the real LLM API (the app's async httpx calls)."""

    async def blocked(self: httpx.AsyncHTTPTransport, request: httpx.Request) -> httpx.Response:
        raise RuntimeError("Tests must not call the real LLM API: use FakeLLM or MockTransport")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", blocked)


# --- Tests that need a real database ----------------------------------------


@pytest.fixture(scope="session")
def server() -> Iterator[Settings]:
    """Settings for a throwaway PostgreSQL and Valkey (synthetic credentials)."""
    postgres = PostgresContainer("postgres:16", username="xhr", password="test-only", dbname="xhr")
    with postgres as pg, ValkeyContainer(VALKEY_IMAGE) as valkey:
        yield Settings(
            _env_file=None,
            app_env="test",
            database_url=SecretStr(pg.get_connection_url(driver=None)),
            redis_url=SecretStr(f"redis://{valkey.get_host()}:{valkey.get_exposed_port()}/0"),
        )


def alembic_config(settings: Settings) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["settings"] = settings
    return config


@pytest.fixture
def db(server: Settings) -> Iterator[Settings]:
    """An empty database with all tables; the tables are removed after the test."""
    config = alembic_config(server)
    command.upgrade(config, "head")
    yield server
    command.downgrade(config, "base")
    with Redis.from_url(server.redis_url.get_secret_value()) as redis:
        redis.flushall()


def run_sql(settings: Settings, sql: str, **values: Any) -> list[Any]:
    """Run one SQL command, save it, and return its rows (if it gives any)."""

    async def run() -> list[Any]:
        engine = create_engine(settings)
        try:
            async with engine.begin() as conn:
                result = await conn.execute(text(sql), values)
                return [tuple(row) for row in result] if result.returns_rows else []
        finally:
            await engine.dispose()

    return asyncio.run(run())


class FakeClock:
    """A clock that moves only when the test says so."""

    def __init__(self) -> None:
        self.now = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def move(self, **time: float) -> None:
        self.now += timedelta(**time)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def seeded_client(db: Settings, clock: FakeClock) -> Iterator[TestClient]:
    """The real app on the throwaway database with the 50 fake employees."""
    asyncio.run(seed(db))
    with TestClient(create_app(db, clock)) as client:  # "with" runs the app's start and stop steps
        yield client
