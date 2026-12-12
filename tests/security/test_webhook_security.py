"""P0-S1 (bad signatures are refused) and the no-message-content-in-logs rule."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.channel import router
from app.channel.client import FakeWhatsAppClient
from tests.whatsapp_payloads import PHONE, envelope, message, sign, status, text, to_body

BODY = to_body(text("hello"))


@pytest.mark.parametrize(
    "headers",
    [
        {},  # missing
        {"X-Hub-Signature-256": sign(BODY, secret="wrong-secret")},
        {"X-Hub-Signature-256": sign(BODY + b" ")},  # signature of a different body
        {"X-Hub-Signature-256": "sha256=not-hex"},
    ],
    ids=["missing", "wrong-secret", "other-body", "garbage"],
)
def test_P0_S1_bad_signature_gets_403_and_nothing_processed(
    webhook: tuple[TestClient, FakeWhatsAppClient],
    monkeypatch: pytest.MonkeyPatch,
    headers: dict[str, str],
) -> None:
    client, fake = webhook
    calls: list[object] = []

    async def spy(*args: object) -> None:
        calls.append(args)

    monkeypatch.setattr(router, "handle_payload", spy)

    response = client.post("/webhook", content=BODY, headers=headers)

    assert response.status_code == 403
    assert calls == []
    assert fake.sent == []


def test_T0_3_logs_never_contain_message_content_or_full_phone(
    webhook: tuple[TestClient, FakeWhatsAppClient], caplog: pytest.LogCaptureFixture
) -> None:
    client, fake = webhook
    caplog.set_level(logging.DEBUG)
    payloads = [
        text("SYNTH-SECRET-TEXT"),
        envelope([message("image", {"id": "m1", "caption": "SYNTH-SECRET-CAPTION"})]),
        envelope([message("audio", {"id": "m2"})]),
        envelope([message("sticker", {"id": "m3"})]),
        status("read"),
    ]
    for payload in payloads:
        body = to_body(payload)
        client.post("/webhook", content=body, headers={"X-Hub-Signature-256": sign(body)})

    assert len(fake.sent) == 3  # the requests really were processed
    logs = caplog.text
    assert "SYNTH-SECRET-TEXT" not in logs
    assert "SYNTH-SECRET-CAPTION" not in logs
    assert PHONE not in logs
    assert "*******0001" in logs  # masked number is what we log instead
