"""P0-U2: the payload parser handles every message type without crashing."""

from typing import Any

import pytest

from app.channel.parser import (
    AudioMessage,
    ImageMessage,
    StatusUpdate,
    TextMessage,
    UnknownMessage,
    parse_webhook,
)
from tests.whatsapp_payloads import PHONE, envelope, message, status, text


def test_P0_U2_text() -> None:
    assert parse_webhook(text("hello")) == [TextMessage("wamid.1", PHONE, "hello")]


def test_P0_U2_image() -> None:
    payload = envelope([message("image", {"id": "media-1", "caption": "a photo"})])
    assert parse_webhook(payload) == [ImageMessage("wamid.1", PHONE, "media-1", "a photo")]


def test_P0_U2_audio() -> None:
    payload = envelope([message("audio", {"id": "media-2"})])
    assert parse_webhook(payload) == [AudioMessage("wamid.1", PHONE, "media-2")]


def test_P0_U2_delivery_status() -> None:
    assert parse_webhook(status("delivered")) == [StatusUpdate("wamid.9", PHONE, "delivered")]


@pytest.mark.parametrize(("kind", "expected_type"), [("sticker", "sticker"), ("", "missing")])
def test_P0_U2_unknown_type(kind: str, expected_type: str) -> None:
    assert parse_webhook(envelope([message(kind)])) == [
        UnknownMessage("wamid.1", PHONE, expected_type)
    ]


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        "text",
        {},
        {"entry": "x"},
        {"entry": [{"changes": [{"value": "x"}]}]},
        envelope(["not-a-dict", 5]),
        envelope([{"type": 5, "text": "not-a-dict"}]),
        envelope([message("text", {"body": 123})]),
    ],
)
def test_P0_U2_malformed_payload_does_not_crash(payload: Any) -> None:
    events = parse_webhook(payload)
    assert isinstance(events, list)


def test_P0_U2_repr_hides_phone_text_and_caption() -> None:
    events = parse_webhook(
        envelope(
            [message("text", {"body": "secret words"}), message("image", {"caption": "my cap"})],
            statuses=[{"id": "w", "status": "read", "recipient_id": PHONE}],
        )
    )
    shown = repr(events)
    for private in (PHONE, "secret words", "my cap"):
        assert private not in shown
