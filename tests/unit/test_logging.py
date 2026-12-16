"""T0.3: masked logging. Message content and phone numbers never reach the logs."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.core.masking import install_log_masking, mask_phone, mask_text
from tests.conftest import PHONE, SECRET_TEXT


def test_T0_3_mask_phone_keeps_only_last_four() -> None:
    assert mask_phone("94771234567") == "*******4567"
    assert mask_phone("123") == "****"


def test_T0_3_mask_text_hides_only_long_digit_runs() -> None:
    assert mask_text("call 0771234567 now") == "call ******4567 now"
    assert mask_text("NIC 200012345678") == "NIC ********5678"
    assert mask_text("NIC 912345678V") == "NIC *****5678V"
    for birthday in ("1990-05-17", "17/05/1990", "17.5.1990"):
        assert mask_text(f"born {birthday}, ok") == "born [date], ok"
    # Short numbers stay readable: status codes, times, ports.
    assert mask_text("GET /x 404 12.5ms port 8000") == "GET /x 404 12.5ms port 8000"


def test_T0_3_every_log_line_is_masked(caplog: pytest.LogCaptureFixture) -> None:
    install_log_masking()
    logging.getLogger("any.library").warning("user %s said hi", PHONE)

    assert PHONE not in caplog.text
    assert "4567" in caplog.text


def test_T0_3_never_log_message_content(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    client.post(f"/test/echo?phone={PHONE}", json={"message": SECRET_TEXT})
    client.post("/test/echo", json={"message": SECRET_TEXT * 5})  # 422
    client.get("/test/crash")  # error message contains phone and text

    assert caplog.text  # the access log did write lines
    assert SECRET_TEXT not in caplog.text
    assert PHONE not in caplog.text


def test_T0_3_access_log_has_method_path_status_and_id(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="app.access")

    response = client.get("/api/v1/version")

    request_id = response.headers["X-Request-ID"]
    assert "GET /api/v1/version 200" in caplog.text
    assert f"request_id={request_id}" in caplog.text
