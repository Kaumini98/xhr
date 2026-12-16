"""Code that runs around every request.

RequestContextMiddleware: gives each request an ID (X-Request-ID header), writes
one access-log line, and turns crashes into a 500 in the one error format.
BodySizeLimitMiddleware: refuses request bodies bigger than the limit (413).

Logging rule: method, path pattern, status, time and request ID only. Never the body,
query string or headers: they can hold message text or phone numbers. The pattern, e.g.
/employees/{employee_id}/lookup, hides what the user typed into the path.
"""

import json
import logging
import re
import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import RequestTooLarge, error_body
from app.core.masking import LONG_DIGITS

logger = logging.getLogger("app.access")

REQUEST_ID_HEADER = "x-request-id"
# A caller's own ID is reused only if it is short and plain.
SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
# Our IDs use letters a-p instead of hex digits, so log masking (9+ digits) never
# changes them and the ID in the log always matches the ID the user sees.
DIGITS_TO_LETTERS = str.maketrans("0123456789", "ghijklmnop")


def new_request_id() -> str:
    """A random 32-letter ID, e.g. "bcadhefg..." (same randomness as a UUID)."""
    return uuid.uuid4().hex.translate(DIGITS_TO_LETTERS)


def _usable_caller_id(given: str | None) -> bool:
    return bool(given and SAFE_REQUEST_ID.fullmatch(given) and not LONG_DIGITS.search(given))


def _header(scope: Scope, name: str) -> str | None:
    for key, value in scope["headers"]:
        if key.decode("latin-1").lower() == name:
            return str(value.decode("latin-1"))
    return None


def _path_for_log(scope: Scope) -> str:
    """The pattern of the endpoint that answered; "(no route)" if none did."""
    return str(getattr(scope.get("route"), "path", "(no route)"))


async def send_error(send: Send, status: int, message: str, request_id: str) -> None:
    """Send an error response in the one JSON format."""
    body = json.dumps(error_body(status, message, request_id)).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        given = _header(scope, REQUEST_ID_HEADER)
        request_id = given if given and _usable_caller_id(given) else new_request_id()
        scope.setdefault("state", {})["request_id"] = request_id
        started = time.perf_counter()
        status = 500
        response_started = False

        async def send_with_id(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status, response_started = message["status"], True
                headers = [h for h in message.get("headers", []) if h[0].lower() != b"x-request-id"]
                headers.append((b"x-request-id", request_id.encode()))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            # Only the error type: the error message could contain personal data.
            logger.error("unhandled %s (request_id=%s)", type(exc).__name__, request_id)
            if response_started:  # too late to send an error body
                raise
            await send_error(send_with_id, 500, "Internal server error", request_id)
        finally:
            ms = (time.perf_counter() - started) * 1000
            logger.info(
                "%s %s %d %.1fms request_id=%s",
                scope["method"],
                _path_for_log(scope),
                status,
                ms,
                request_id,
            )


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    def limit_for(self, scope: Scope) -> int:
        """The size limit for this request. Phase 4 can give upload paths a bigger one here."""
        return self.max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        limit = self.limit_for(scope)
        declared = _header(scope, "content-length")
        if declared is not None and declared.isdigit() and int(declared) > limit:
            request_id = scope.get("state", {}).get("request_id", "unknown")
            await send_error(send, 413, "Request body is too large", request_id)
            return

        # The declared size can be missing or wrong, so also count the real bytes.
        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise RequestTooLarge()
            return message

        await self.app(scope, counting_receive, send)
