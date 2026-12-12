"""Synthetic WhatsApp webhook payloads and signing helpers for tests. No real data."""

import hashlib
import hmac
import json
from typing import Any

APP_SECRET = "test-app-secret"
VERIFY_TOKEN = "test-verify-token"
PHONE = "94770000001"  # synthetic number


def sign(body: bytes, secret: str = APP_SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def envelope(
    messages: list[Any] | None = None, statuses: list[Any] | None = None
) -> dict[str, Any]:
    value: dict[str, Any] = {"messaging_product": "whatsapp"}
    if messages is not None:
        value["messages"] = messages
    if statuses is not None:
        value["statuses"] = statuses
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "0", "changes": [{"field": "messages", "value": value}]}],
    }


def message(
    kind: str, content: dict[str, Any] | None = None, msg_id: str = "wamid.1"
) -> dict[str, Any]:
    msg: dict[str, Any] = {"from": PHONE, "id": msg_id, "timestamp": "1700000000", "type": kind}
    if content is not None:
        msg[kind] = content
    return msg


def text(body: str) -> dict[str, Any]:
    return envelope([message("text", {"body": body})])


def status(state: str = "delivered") -> dict[str, Any]:
    return envelope(statuses=[{"id": "wamid.9", "status": state, "recipient_id": PHONE}])


def to_body(payload: Any) -> bytes:
    return json.dumps(payload).encode()
