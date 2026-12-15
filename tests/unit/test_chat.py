"""P0-U1: chat request validation. T0.5: the echo reply, and no message text in logs."""

import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1 import MAX_MESSAGE_LENGTH, ChatRequest
from tests.conftest import PHONE, SECRET_TEXT

URL = "/api/v1/chat"


@pytest.mark.parametrize(
    "message",
    ["", "   ", "\n\t", "x" * (MAX_MESSAGE_LENGTH + 1)],
    ids=["empty", "spaces", "newline-tab", "too-long"],
)
def test_P0_U1_chat_rejects_empty_and_too_long(client: TestClient, message: str) -> None:
    response = client.post(URL, json={"message": message})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "body.message"
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_P0_U1_chat_rejects_missing_message(client: TestClient) -> None:
    assert client.post(URL, json={}).status_code == 422


# "අ" is a Sinhala letter: the limit counts characters, not bytes.
@pytest.mark.parametrize("letter", ["x", "අ"], ids=["english", "sinhala"])
def test_P0_U1_chat_limit_is_1000_characters(letter: str) -> None:
    assert ChatRequest(message=letter * 1000).message == letter * 1000
    with pytest.raises(ValidationError):
        ChatRequest(message=letter * 1001)


@pytest.mark.parametrize("message", ["hello", "  two\nlines  ", "ආයුබෝවන්"])
def test_T0_5_chat_replies_with_the_same_text(client: TestClient, message: str) -> None:
    response = client.post(URL, json={"message": message})

    assert response.status_code == 200
    assert response.json() == {"reply": message}


def test_T0_5_chat_never_logs_the_message(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    accepted = client.post(URL, json={"message": f"{SECRET_TEXT} {PHONE}"})
    too_long = (SECRET_TEXT * 50)[: MAX_MESSAGE_LENGTH + 1]
    rejected = client.post(URL, json={"message": too_long})

    assert (accepted.status_code, rejected.status_code) == (200, 422)
    assert "POST /api/v1/chat 422" in caplog.text
    assert SECRET_TEXT not in caplog.text + rejected.text
    assert PHONE not in caplog.text
