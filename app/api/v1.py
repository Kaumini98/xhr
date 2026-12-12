"""Version 1 of the REST API. Every endpoint here is served under /api/v1."""

from fastapi import APIRouter

APP_NAME = "XHR"
APP_VERSION = "0.1.0"

router = APIRouter(prefix="/api/v1")


@router.get("/version")
async def version() -> dict[str, str]:
    """Name and version of the running API."""
    return {"name": APP_NAME, "version": APP_VERSION}
