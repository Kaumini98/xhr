"""Shared test fixtures."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.channel.client import FakeWhatsAppClient, get_whatsapp_client
from app.core.config import Settings, get_settings
from app.main import app
from tests.whatsapp_payloads import APP_SECRET, VERIFY_TOKEN


@pytest.fixture
def webhook() -> Iterator[tuple[TestClient, FakeWhatsAppClient]]:
    """A test client whose /webhook uses test secrets and a fake WhatsApp sender.

    TestClient runs background tasks before returning, so `fake.sent` is ready to check.
    """
    fake = FakeWhatsAppClient()
    settings = Settings(
        _env_file=None,  # ignore your local .env
        wa_app_secret=SecretStr(APP_SECRET),
        wa_verify_token=SecretStr(VERIFY_TOKEN),
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_whatsapp_client] = lambda: fake
    yield TestClient(app), fake
    app.dependency_overrides.clear()
