"""P0-S1: CORS allows only the web app's origin; request size is limited."""

from collections.abc import Iterator

from fastapi.testclient import TestClient

from tests.conftest import MAX_BYTES, WEB_ORIGIN

EVIL_ORIGIN = "http://evil.example"


def _preflight(client: TestClient, origin: str) -> dict[str, str]:
    """What a browser asks before sending a POST from another origin."""
    response = client.options(
        "/test/echo",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    return dict(response.headers)


def test_P0_S1_cors_allows_web_app_origin(client: TestClient) -> None:
    headers = _preflight(client, WEB_ORIGIN)
    assert headers["access-control-allow-origin"] == WEB_ORIGIN

    response = client.get("/api/v1/version", headers={"Origin": WEB_ORIGIN})
    assert response.headers["access-control-allow-origin"] == WEB_ORIGIN
    # The web app may read the request ID (to show it in error messages).
    assert "x-request-id" in response.headers["access-control-expose-headers"].lower()


def test_P0_S1_cors_rejects_other_origins(client: TestClient) -> None:
    headers = _preflight(client, EVIL_ORIGIN)
    assert "access-control-allow-origin" not in headers

    response = client.get("/api/v1/version", headers={"Origin": EVIL_ORIGIN})
    assert "access-control-allow-origin" not in response.headers


def test_P0_S1_body_at_limit_is_accepted(client: TestClient) -> None:
    body = b'{"message": "hi"}'.ljust(MAX_BYTES)  # JSON allows trailing spaces
    response = client.post("/test/echo", content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 200


def test_P0_S1_oversized_body_with_declared_size_is_rejected(client: TestClient) -> None:
    response = client.post("/test/echo", content=b"x" * (MAX_BYTES + 1))
    assert response.status_code == 413


def test_P0_S1_oversized_body_without_declared_size_is_rejected(client: TestClient) -> None:
    def chunks() -> Iterator[bytes]:  # streamed: no Content-Length header
        for _ in range(4):
            yield b"x" * (MAX_BYTES // 2)

    response = client.post(
        "/test/echo", content=chunks(), headers={"Content-Type": "application/json"}
    )
    assert "content-length" not in response.request.headers
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"
