"""One JSON error format for every error the API returns:

    {"error": {"code": "not_found", "message": "Not Found", "request_id": "..."}}

Validation errors (422) also list the bad fields in "details", but never the
value that was sent: it could be personal data.
"""

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "request_too_large",
    422: "validation_error",
    423: "locked",
    429: "too_many_requests",
    500: "internal_error",
    503: "service_unavailable",
}


class RequestTooLarge(HTTPException):
    """Raised while reading a body that grows past the size limit.

    It is an HTTPException so FastAPI passes it on unchanged (other errors raised
    while reading the body are turned into a 400).
    """

    def __init__(self) -> None:
        super().__init__(status_code=413, detail="Request body is too large")


def error_body(
    status_code: int, message: str, request_id: str, details: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    """Build the JSON error body."""
    error: dict[str, Any] = {
        "code": CODES.get(status_code, "error"),
        "message": message,
        "request_id": request_id,
    }
    if details is not None:
        error["details"] = details
    return {"error": error}


def request_id_of(request: Request) -> str:
    """The ID that RequestContextMiddleware gave this request."""
    return str(getattr(request.state, "request_id", "unknown"))


async def _http_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    status = exc.status_code
    message = exc.detail if isinstance(exc.detail, str) else HTTPStatus(status).phrase
    return JSONResponse(
        error_body(status, message, request_id_of(request)),
        status_code=status,
        headers=exc.headers,
    )


async def _validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    details = [
        {"field": ".".join(str(part) for part in err["loc"]), "message": err["msg"]}
        for err in exc.errors()
    ]
    body = error_body(422, "Request is not valid", request_id_of(request), details)
    return JSONResponse(body, status_code=422)


def add_error_handlers(app: FastAPI) -> None:
    """Make FastAPI use the one error format. Crashes (500) are handled in middleware."""
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
