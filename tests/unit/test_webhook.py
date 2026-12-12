"""T0.3: /webhook verification, replies, and the real WhatsApp client (network faked)."""

import asyncio
import json
import logging

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.channel.client import FakeWhatsAppClient, WhatsAppClient
from app.channel.handler import MEDIA_REPLY, handle_payload
from app.channel.masking import mask_phone
from app.core.config import Settings
from tests.whatsapp_payloads import (
    PHONE,
    VERIFY_TOKEN,
    envelope,
    message,
    sign,
    status,
    text,
    to_body,
)

Webhook = tuple[TestClient, FakeWhatsAppClient]


def _post(client: TestClient, body: bytes) -> httpx.Response:
    return client.post("/webhook", content=body, headers={"X-Hub-Signature-256": sign(body)})


def test_T0_3_get_verification_returns_challenge(webhook: Webhook) -> None:
    client, _ = webhook
    params = {"hub.mode": "subscribe", "hub.verify_token": VERIFY_TOKEN, "hub.challenge": "12345"}

    response = client.get("/webhook", params=params)

    assert response.status_code == 200
    assert response.text == "12345"


@pytest.mark.parametrize(
    "params",
    [
        {"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"},
        {"hub.mode": "unsubscribe", "hub.verify_token": VERIFY_TOKEN, "hub.challenge": "1"},
        {"hub.mode": "subscribe", "hub.verify_token": VERIFY_TOKEN},
        {},
    ],
)
def test_T0_3_get_verification_rejects_bad_requests(
    webhook: Webhook, params: dict[str, str]
) -> None:
    client, _ = webhook
    assert client.get("/webhook", params=params).status_code == 403


def test_T0_3_text_is_echoed(webhook: Webhook) -> None:
    client, fake = webhook
    response = _post(client, to_body(text("hello")))
    assert response.status_code == 200
    assert fake.sent == [(PHONE, "hello")]


@pytest.mark.parametrize("kind", ["image", "audio"])
def test_T0_3_image_and_audio_get_text_only_reply(webhook: Webhook, kind: str) -> None:
    client, fake = webhook
    _post(client, to_body(envelope([message(kind, {"id": "m1"})])))
    assert fake.sent == [(PHONE, MEDIA_REPLY)]


@pytest.mark.parametrize("payload", [status(), envelope([message("sticker")])])
def test_T0_3_status_and_unknown_get_no_reply(webhook: Webhook, payload: dict[str, object]) -> None:
    client, fake = webhook
    assert _post(client, to_body(payload)).status_code == 200
    assert fake.sent == []


@pytest.mark.parametrize("body", [b"not json", b"[1, 2]"])
def test_T0_3_signed_non_json_object_gets_400(webhook: Webhook, body: bytes) -> None:
    client, fake = webhook
    assert _post(client, body).status_code == 400
    assert fake.sent == []


def test_T0_3_send_failure_does_not_stop_other_events() -> None:
    class Flaky(FakeWhatsAppClient):
        async def send_text(self, to: str, text: str) -> None:
            if text == "boom":
                raise RuntimeError("boom")
            await super().send_text(to, text)

    fake = Flaky()
    asyncio.run(
        handle_payload(envelope([message("text", {"body": "boom"}), message("audio")]), fake)
    )
    assert fake.sent == [(PHONE, MEDIA_REPLY)]


def test_T0_3_mask_phone_keeps_only_last_four() -> None:
    assert mask_phone("94771234567") == "*******4567"
    assert mask_phone("123") == "****"


def test_T0_3_real_client_sends_to_graph_api(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    seen: list[httpx.Request] = []

    def reply(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200 if len(seen) == 1 else 500)

    settings = Settings(
        _env_file=None,
        wa_access_token=SecretStr("synthetic-token"),
        wa_phone_number_id="555",
        wa_api_version="v99.0",
    )
    client = WhatsAppClient(settings, transport=httpx.MockTransport(reply))

    asyncio.run(client.send_text(PHONE, "hi"))
    asyncio.run(client.send_text(PHONE, "hi again"))  # this one gets HTTP 500

    assert str(seen[0].url) == "https://graph.facebook.com/v99.0/555/messages"
    assert seen[0].headers["Authorization"] == "Bearer synthetic-token"
    assert json.loads(seen[0].content)["text"] == {"body": "hi"}
    assert "HTTP 500" in caplog.text
    assert PHONE not in caplog.text
    assert "synthetic-token" not in caplog.text
