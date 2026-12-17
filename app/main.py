"""XHR web application entry point.

Run locally with: uv run uvicorn app.main:app --reload
API docs (OpenAPI): http://localhost:8000/docs
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.api import auth, registration, v1
from app.core.clock import Clock, utc_now
from app.core.config import Settings, get_settings
from app.core.db import create_engine
from app.core.errors import add_error_handlers
from app.core.health import run_checks
from app.core.llm import ChatModel, build_model
from app.core.masking import install_log_masking
from app.core.memory import ConversationMemory
from app.core.middleware import BodySizeLimitMiddleware, RequestContextMiddleware
from app.core.rate_limit import RateLimiter
from app.core.sessions import SessionStore


async def health(
    response: Response, settings: Annotated[Settings, Depends(get_settings)]
) -> dict[str, Any]:
    """Report the API status and each dependency (postgres, redis).

    Returns 200 when everything is "ok", and 503 when any dependency is "down".
    """
    checks = await run_checks(settings)
    healthy = all(result == "ok" for result in checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ok" if healthy else "unhealthy", "checks": checks}


def create_app(
    settings: Settings | None = None, clock: Clock = utc_now, model: ChatModel | None = None
) -> FastAPI:
    """Build the API. Tests pass their own settings, clock and model; the server uses `.env`."""
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s: %(message)s")
    install_log_masking()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Runs when the server starts (before yield) and stops (after yield)."""
        # First, so a wrong model setting stops the server before anything is opened.
        app.state.model = model or build_model(settings)
        # Both connect on first use, not here.
        app.state.engine = create_engine(settings)
        redis = Redis.from_url(settings.redis_url.get_secret_value())
        app.state.sessions = SessionStore(redis, clock)
        app.state.memory = ConversationMemory(redis, clock)
        app.state.limiter = RateLimiter(redis, settings)
        yield
        await redis.aclose()
        await app.state.engine.dispose()

    app = FastAPI(title=v1.APP_NAME, version=v1.APP_VERSION, lifespan=lifespan)
    app.state.clock = clock
    # Development uses plain HTTP, where a browser may refuse a "Secure" cookie.
    app.state.secure_cookies = settings.app_env not in {"local", "test"}
    app.add_api_route("/health", health, methods=["GET"])
    app.include_router(v1.router)
    app.include_router(registration.router)
    app.include_router(auth.router)
    add_error_handlers(app)

    # The middleware added last runs first: request ID -> CORS -> size limit -> app.
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_request_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,  # lets the web app send the session cookie
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    return app


app = create_app()
