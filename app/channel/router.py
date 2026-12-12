"""The /webhook endpoints that Meta calls."""

import hmac
import json
import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse

from app.channel.client import WhatsAppSender, get_whatsapp_client
from app.channel.handler import handle_payload
from app.channel.signature import is_valid_signature
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/webhook", response_class=PlainTextResponse)
async def verify_webhook(
    settings: Annotated[Settings, Depends(get_settings)],
    mode: Annotated[str | None, Query(alias="hub.mode")] = None,
    token: Annotated[str | None, Query(alias="hub.verify_token")] = None,
    challenge: Annotated[str | None, Query(alias="hub.challenge")] = None,
) -> str:
    """Meta's one-time check: if the token matches ours, echo the challenge back."""
    expected = settings.wa_verify_token.get_secret_value()
    token_ok = bool(expected) and hmac.compare_digest((token or "").encode(), expected.encode())
    if mode != "subscribe" or not token_ok or challenge is None:
        logger.warning("webhook verification rejected")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return challenge


@router.post("/webhook")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[WhatsAppSender, Depends(get_whatsapp_client)],
) -> dict[str, str]:
    """Check the signature, answer 200 at once, and handle the payload in the background."""
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not is_valid_signature(body, signature, settings.wa_app_secret.get_secret_value()):
        logger.warning("webhook rejected: missing or wrong signature")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    try:
        payload = json.loads(body)
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)
    background_tasks.add_task(handle_payload, payload, client)
    return {"status": "received"}
