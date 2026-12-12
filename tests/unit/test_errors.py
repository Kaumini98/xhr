"""P0-U2: every error uses one JSON format with a request ID."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.masking import mask_text
from app.core.middleware import new_request_id
from tests.conftest import MAX_BYTES, SECRET_TEXT


def _assert_error_format(response: httpx.Response, status: int, code: str) -> None:
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert isinstance(error["message"], str) and error["message"]
    # The ID in the body is the same as the one in the header.
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_P0_U2_not_found_uses_error_format(client: TestClient) -> None:
    _assert_error_format(client.get("/api/v1/nothing-here"), 404, "not_found")


def test_P0_U2_wrong_method_uses_error_format(client: TestClient) -> None:
    _assert_error_format(client.delete("/api/v1/version"), 405, "method_not_allowed")


def test_P0_U2_validation_error_lists_fields_but_not_input(client: TestClient) -> None:
    response = client.post("/test/echo", json={"message": SECRET_TEXT * 5})

    _assert_error_format(response, 422, "validation_error")
    details = response.json()["error"]["details"]
    assert details[0]["field"] == "body.message"
    assert SECRET_TEXT not in response.text


def test_P0_U2_bad_json_uses_error_format(client: TestClient) -> None:
    response = client.post(
        "/test/echo", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    _assert_error_format(response, 422, "validation_error")


def test_P0_U2_too_large_uses_error_format(client: TestClient) -> None:
    response = client.post("/test/echo", content=b"x" * (MAX_BYTES + 1))
    _assert_error_format(response, 413, "request_too_large")


def test_P0_U2_crash_gives_500_without_details(client: TestClient) -> None:
    response = client.get("/test/crash")

    _assert_error_format(response, 500, "internal_error")
    assert response.json()["error"]["message"] == "Internal server error"
    assert SECRET_TEXT not in response.text


def test_P0_U2_success_responses_also_have_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/version")

    assert response.status_code == 200
    assert response.json() == {"name": "XHR", "version": "0.1.0"}
    assert len(response.headers["X-Request-ID"]) == 32


def test_P0_U2_each_request_gets_a_new_id(client: TestClient) -> None:
    first = client.get("/api/v1/version").headers["X-Request-ID"]
    second = client.get("/api/v1/version").headers["X-Request-ID"]
    assert first != second


def test_P0_U2_safe_caller_id_is_reused(client: TestClient) -> None:
    response = client.get("/api/v1/nope", headers={"X-Request-ID": "web-abc.123"})
    assert response.headers["X-Request-ID"] == "web-abc.123"
    assert response.json()["error"]["request_id"] == "web-abc.123"


def test_P0_U2_generated_ids_survive_log_masking() -> None:
    for _ in range(200):
        request_id = new_request_id()
        assert len(request_id) == 32
        assert mask_text(request_id) == request_id


@pytest.mark.parametrize("bad_id", ["has spaces", "x" * 65, "<script>", "id-0771234567"])
def test_P0_U2_unsafe_caller_id_is_replaced(client: TestClient, bad_id: str) -> None:
    response = client.get("/api/v1/version", headers={"X-Request-ID": bad_id})
    assert response.headers["X-Request-ID"] != bad_id
