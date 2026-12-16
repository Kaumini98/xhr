"""P1-E1: XHR remembers a name until "reset". T1.6: memory is never shared.

FakeLLM replies from a script, so these tests check what XHR sends to the model.
"""

from fastapi.testclient import TestClient

from app.core.llm import FakeLLM
from tests.conftest import add_account, log_in, use_fake_llm


def say(client: TestClient, message: str) -> str:
    response = client.post("/api/v1/chat", json={"message": message})
    assert response.status_code == 200
    return str(response.json()["reply"])


def last_sent(fake: FakeLLM) -> str:
    return str(fake.calls[-1][0])


def test_P1_E1_name_is_remembered_until_reset(logged_in: TestClient) -> None:
    small_talk = [f"Small talk {n}" for n in range(1, 5)]
    script = ["Hello Nimal!", *small_talk, "You are Nimal.", "I do not know your name."]
    fake = use_fake_llm(logged_in, script)

    say(logged_in, "Hi, my name is Nimal")
    for text in small_talk:
        say(logged_in, text)
    assert say(logged_in, "What is my name?") == "You are Nimal."  # 5 turns later
    assert "my name is Nimal" in last_sent(fake)

    assert "forgotten" in say(logged_in, "Reset")
    say(logged_in, "What is my name?")
    assert fake.calls[-1][0] == [{"role": "user", "content": "What is my name?"}]


def test_T1_6_memory_is_never_shared_between_users(logged_in: TestClient) -> None:
    add_account(logged_in, 2)
    fake = use_fake_llm(logged_in, ["ok"] * 4)
    say(logged_in, "my secret word is mango")

    log_in(logged_in, 2)  # the same browser, another worker
    say(logged_in, "What is my secret word?")
    assert "mango" not in last_sent(fake)
    # Asking for another ID changes nothing: only the session decides.
    body = {"message": "hi", "employee_id": "EMP0001"}
    logged_in.post("/api/v1/chat?employee_id=EMP0001", json=body)
    assert "mango" not in last_sent(fake)
    say(logged_in, "reset")

    log_in(logged_in, 1)
    say(logged_in, "What is my secret word?")
    assert "mango" in last_sent(fake)  # worker 2's reset did not touch worker 1
