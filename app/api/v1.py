"""Version 1 of the REST API. Every endpoint here is served under /api/v1."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.auth import VerifiedSession
from app.core.chat import answer
from app.core.payslip_card import PayslipCard

APP_NAME = "XHR"
APP_VERSION = "0.1.0"

# Keep in step with MAX_MESSAGE_LENGTH in web/src/api.ts.
MAX_MESSAGE_LENGTH = 1000

router = APIRouter(prefix="/api/v1")


class ChatRequest(BaseModel):
    """What the web app sends: 1 to 1000 characters, not only spaces."""

    # The pattern means "contains at least one character that is not a space".
    message: Annotated[str, Field(min_length=1, max_length=MAX_MESSAGE_LENGTH, pattern=r"\S")]


class ChatReply(BaseModel):
    reply: str
    # T2.8: only for a payslip question. Left out of the answer when there is none.
    payslip: PayslipCard | None = None


@router.get("/version")
async def version() -> dict[str, str]:
    """Name and version of the running API."""
    return {"name": APP_NAME, "version": APP_VERSION}


async def limit_chat(request: Request, session: VerifiedSession) -> None:
    """Count this message for the logged-in worker."""
    await request.app.state.limiter.count_chat(session.employee_id)


@router.post("/chat", dependencies=[Depends(limit_chat)], response_model_exclude_none=True)
async def chat(body: ChatRequest, request: Request, session: VerifiedSession) -> ChatReply:
    """Answer a logged-in worker. Never log the message: it can be personal."""
    state = request.app.state
    result = await answer(
        state.engine, state.clock, state.model, state.memory, state.sessions, session, body.message
    )
    return ChatReply(reply=result.reply, payslip=result.payslip)
