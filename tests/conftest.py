"""Shared test fixtures."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.main import create_app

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
