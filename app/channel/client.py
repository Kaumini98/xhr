"""Send WhatsApp messages.

WhatsAppClient talks to Meta's Graph API. FakeWhatsAppClient only records what it
would send, so tests (and later the simulator) can run without Meta.
Both have the same send_text method, so either can be used.
"""

import logging
from dataclasses import dataclass, field
from typing import Annotated, Protocol

import httpx
from fastapi import Depends

from app.channel.masking import mask_phone
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

SEND_TIMEOUT_SECONDS = 10.0


class WhatsAppSender(Protocol):
    async def send_text(self, to: str, text: str) -> None: ...


class WhatsAppClient:
    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._url = (
            f"https://graph.facebook.com/{settings.wa_api_version}"
            f"/{settings.wa_phone_number_id}/messages"
        )
        self._token = settings.wa_access_token
        self._transport = transport  # tests pass a fake transport; None means real network

    async def send_text(self, to: str, text: str) -> None:
        """Send a text message. Failures are logged (status code only), not raised."""
        async with httpx.AsyncClient(
            transport=self._transport, timeout=SEND_TIMEOUT_SECONDS
        ) as http:
            response = await http.post(
                self._url,
                headers={"Authorization": f"Bearer {self._token.get_secret_value()}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": text},
                },
            )
        if response.is_error:
            logger.error("send to %s failed: HTTP %s", mask_phone(to), response.status_code)
        else:
            logger.info("sent reply to %s", mask_phone(to))


@dataclass
class FakeWhatsAppClient:
    sent: list[tuple[str, str]] = field(default_factory=list)

    async def send_text(self, to: str, text: str) -> None:
        self.sent.append((to, text))


def get_whatsapp_client(settings: Annotated[Settings, Depends(get_settings)]) -> WhatsAppSender:
    """FastAPI dependency; tests replace it with a FakeWhatsAppClient."""
    return WhatsAppClient(settings)
