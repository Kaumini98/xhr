"""XHR web application entry point.

Run locally with: uv run uvicorn app.main:app --reload
"""

from fastapi import FastAPI

app = FastAPI(title="XHR", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the API process is running.

    T0.2 will extend this to also check PostgreSQL and Redis.
    """
    return {"status": "ok"}
