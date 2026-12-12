"""Decide what to do with each incoming event (runs in the background).

Logging rule: only the event kind and the masked phone number. Never the message
text, captions or error messages (they could contain message content).
"""

import logging
from typing import Any

from app.channel.client import WhatsAppSender
from app.channel.masking import mask_phone
from app.channel.parser import (
    AudioMessage,
    Event,
    ImageMessage,
    StatusUpdate,
    TextMessage,
    UnknownMessage,
    parse_webhook,
)

logger = logging.getLogger(__name__)

MEDIA_REPLY = "I can only read text for now"


async def handle_payload(payload: dict[str, Any], client: WhatsAppSender) -> None:
    for event in parse_webhook(payload):
        try:
            await _handle_event(event, client)
        except Exception as exc:  # one bad event must not stop the others
            logger.error("failed to handle %s event: %s", event.kind, type(exc).__name__)


async def _handle_event(event: Event, client: WhatsAppSender) -> None:
    match event:
        case StatusUpdate():
            logger.info("status %s for %s", event.status, mask_phone(event.recipient))
        case TextMessage():
            logger.info("received text from %s", mask_phone(event.sender))
            await client.send_text(event.sender, event.text)  # echo (Phase 0 only)
        case ImageMessage() | AudioMessage():
            logger.info("received %s from %s", event.kind, mask_phone(event.sender))
            await client.send_text(event.sender, MEDIA_REPLY)
        case UnknownMessage():
            logger.info("ignored unknown message type from %s", mask_phone(event.sender))
