"""PIN, login and logout endpoints (T1.4), and the check that protects other endpoints.

To protect an endpoint, add one parameter:

    async def payslip(session: VerifiedSession) -> ...:
        ... session.employee_id ...

Always take the employee ID from the session, never from the request.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from app.api.registration import Engine
from app.core import audit, pin, registration
from app.core.rate_limit import limit_by_ip
from app.core.sessions import SESSION_TIME, Session, SessionStore

COOKIE = "xhr_session"
COOKIE_PATH = "/api"

router = APIRouter(prefix="/api/v1", tags=["login"])


def get_sessions(request: Request) -> SessionStore:
    store: SessionStore = request.app.state.sessions
    return store


Sessions = Annotated[SessionStore, Depends(get_sessions)]


async def require_session(request: Request, sessions: Sessions) -> Session:
    """Refuse the request with 401 unless its session is running and passed the PIN check."""
    token = request.cookies.get(COOKIE)
    session = await sessions.find(token) if token else None
    if session is None or not session.pin_verified:
        raise HTTPException(401, "Please log in with your PIN.")
    return session


VerifiedSession = Annotated[Session, Depends(require_session)]

EmployeeId = Annotated[str, Field(max_length=50)]
# SecretStr hides the value if the request object is ever printed or logged.
Pin = Annotated[SecretStr, Field(max_length=20)]


class SetPinRequest(BaseModel):
    employee_id: EmployeeId
    phone: Annotated[SecretStr, Field(max_length=30)]
    pin: Pin


class LoginRequest(BaseModel):
    employee_id: EmployeeId
    pin: Pin


class Me(BaseModel):
    name: str
    expires_at: datetime


async def _me(engine: Engine, session: Session) -> Me:
    details = await registration.lookup(engine, session.employee_id)
    return Me(name=details.name, expires_at=session.expires_at)


@router.post("/pin", status_code=204, dependencies=[limit_by_ip("pin")])
async def set_pin(body: SetPinRequest, engine: Engine) -> None:
    """Set the first PIN of an account. An existing PIN is never replaced."""
    await pin.set_pin(
        engine, body.employee_id, body.phone.get_secret_value(), body.pin.get_secret_value()
    )


@router.post("/login", dependencies=[limit_by_ip("login")])
async def login(
    body: LoginRequest, request: Request, response: Response, engine: Engine, sessions: Sessions
) -> Me:
    """Check the PIN and start a 15-minute session, kept in a cookie."""
    employee_id = await pin.check_login(
        engine, request.app.state.clock, body.employee_id, body.pin.get_secret_value()
    )
    if old_token := request.cookies.get(COOKIE):
        await sessions.end(old_token)
    token, session = await sessions.start(employee_id, pin_verified=True)
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(SESSION_TIME.total_seconds()),
        path=COOKIE_PATH,
        httponly=True,  # JavaScript cannot read it, so a harmful script cannot steal it
        samesite="strict",  # not sent when another website makes the request
        secure=request.app.state.secure_cookies,  # HTTPS only, except in development
    )
    return await _me(engine, session)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, engine: Engine, sessions: Sessions) -> None:
    """End the session and remove the cookie. Also fine when nobody is logged in."""
    if token := request.cookies.get(COOKIE):
        session = await sessions.find(token)
        # First, so the worker is logged out even if the audit row cannot be saved.
        await sessions.end(token)
        if session is not None:
            async with engine.begin() as conn:
                await audit.record(conn, "logout", "ok", session.employee_id)
    response.delete_cookie(COOKIE, path=COOKIE_PATH)


@router.get("/me")
async def me(session: VerifiedSession, engine: Engine) -> Me:
    """Who is logged in, and until when. The first protected endpoint."""
    return await _me(engine, session)
