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

from app.api import registration, v1
from app.core.config import Settings, get_settings
from app.core.db import create_engine
from app.core.errors import add_error_handlers
from app.core.health import run_checks
from app.core.masking import install_log_masking
from app.core.middleware import BodySizeLimitMiddleware, RequestContextMiddleware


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


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API. Tests pass their own settings; the server uses `.env`."""
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s: %(message)s")
    install_log_masking()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Runs when the server starts (before yield) and stops (after yield)."""
        app.state.engine = create_engine(settings)  # connects on first use, not here
        yield
        await app.state.engine.dispose()

    app = FastAPI(title=v1.APP_NAME, version=v1.APP_VERSION, lifespan=lifespan)
    app.add_api_route("/health", health, methods=["GET"])
    app.include_router(v1.router)
    app.include_router(registration.router)
    add_error_handlers(app)

    # The middleware added last runs first: request ID -> CORS -> size limit -> app.
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_request_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    return app


app = create_app()
