"""Turn a WhatsApp Cloud API webhook payload into simple event objects.

Meta's JSON is deeply nested; this module hides that. It never raises: parts it does
not understand are skipped, and unknown message types become UnknownMessage.

Phone numbers, text and captions use repr=False, so printing or logging an event
never shows them.
"""

from dataclasses import dataclass, field
from typing import Any, ClassVar


@dataclass(frozen=True)
class TextMessage:
    kind: ClassVar[str] = "text"
    message_id: str
    sender: str = field(repr=False)
    text: str = field(repr=False)


@dataclass(frozen=True)
class ImageMessage:
    kind: ClassVar[str] = "image"
    message_id: str
    sender: str = field(repr=False)
    media_id: str
    caption: str = field(repr=False)


@dataclass(frozen=True)
class AudioMessage:
    kind: ClassVar[str] = "audio"
    message_id: str
    sender: str = field(repr=False)
    media_id: str


@dataclass(frozen=True)
class UnknownMessage:
    kind: ClassVar[str] = "unknown"
    message_id: str
    sender: str = field(repr=False)
    type: str


@dataclass(frozen=True)
class StatusUpdate:
    """Meta telling us what happened to a message we sent (sent, delivered, read, failed)."""

    kind: ClassVar[str] = "status"
    message_id: str
    recipient: str = field(repr=False)
    status: str


Event = TextMessage | ImageMessage | AudioMessage | UnknownMessage | StatusUpdate


def parse_webhook(payload: Any) -> list[Event]:
    """Return every message and status update found in the payload, in order."""
    events: list[Event] = []
    for value in _change_values(payload):
        for message in _dicts(value.get("messages")):
            events.append(_parse_message(message))
        for status in _dicts(value.get("statuses")):
            events.append(
                StatusUpdate(
                    message_id=_str(status.get("id")),
                    recipient=_str(status.get("recipient_id")),
                    status=_str(status.get("status")),
                )
            )
    return events


def _parse_message(message: dict[str, Any]) -> Event:
    message_id = _str(message.get("id"))
    sender = _str(message.get("from"))
    kind = _str(message.get("type"))
    # The content sits under a key named after the type, e.g. {"type": "text", "text": {...}}.
    content = message.get(kind) if kind else None
    if not isinstance(content, dict):
        content = {}
    if kind == "text":
        return TextMessage(message_id, sender, _str(content.get("body")))
    if kind == "image":
        return ImageMessage(
            message_id, sender, _str(content.get("id")), _str(content.get("caption"))
        )
    if kind == "audio":
        return AudioMessage(message_id, sender, _str(content.get("id")))
    return UnknownMessage(message_id, sender, kind or "missing")


def _change_values(payload: Any) -> list[dict[str, Any]]:
    """Payload shape: {"entry": [{"changes": [{"value": {...}}]}]}. Return each value."""
    if not isinstance(payload, dict):
        return []
    values = []
    for entry in _dicts(payload.get("entry")):
        for change in _dicts(entry.get("changes")):
            value = change.get("value")
            if isinstance(value, dict):
                values.append(value)
    return values


def _dicts(value: Any) -> list[dict[str, Any]]:
    """Return the dict items of a list; anything else gives an empty list."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _str(value: Any) -> str:
    return value if isinstance(value, str) else ""
