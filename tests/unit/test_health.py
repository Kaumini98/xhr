"""Unit tests for GET /health. The real Postgres/Redis checks are replaced by fakes."""

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core import health
from app.core.config import Settings, get_settings
from app.main import app

client = TestClient(app)


async def _ok(settings: Settings) -> None:
    return None


async def _fail(settings: Settings) -> None:
    raise ConnectionError("synthetic failure")


def test_T0_1_health_returns_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "CHECKS", {"postgres": _ok, "redis": _ok})

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"postgres": "ok", "redis": "ok"}}


def test_T0_2_health_returns_503_when_a_dependency_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "CHECKS", {"postgres": _ok, "redis": _fail})

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "checks": {"postgres": "ok", "redis": "down"}}


def test_T0_2_health_does_not_log_connection_urls(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def _fail_with_url(settings: Settings) -> None:
        raise ConnectionError(f"cannot reach {settings.database_url.get_secret_value()}")

    monkeypatch.setattr(health, "CHECKS", {"postgres": _fail_with_url})
    fake = Settings(database_url=SecretStr("postgresql://xhr:synthetic-secret@db:5432/xhr"))
    app.dependency_overrides[get_settings] = lambda: fake
    try:
        client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert "synthetic-secret" not in caplog.text
    assert "postgres" in caplog.text
