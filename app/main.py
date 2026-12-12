"""XHR web application entry point.

Run locally with: uv run uvicorn app.main:app --reload
"""

from typing import Annotated, Any

from fastapi import Depends, FastAPI, Response, status

from app.channel.router import router as webhook_router
from app.core.config import Settings, get_settings
from app.core.health import run_checks

app = FastAPI(title="XHR", version="0.1.0")
app.include_router(webhook_router)


@app.get("/health")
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
