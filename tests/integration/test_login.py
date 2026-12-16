"""T1.4: PIN, login, lock and sessions, with a throwaway PostgreSQL and Valkey."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient
from redis import Redis

from app.admin import run as admin
from app.core.config import Settings
from app.main import create_app
from tests.conftest import WEB_ORIGIN, FakeClock, run_sql

PIN = "2580"
PHONE = "0000000001"
WRONG = "Employee ID or PIN is wrong. After 3 wrong PINs the account is locked for 30 minutes."
LOCKED = (
    "Too many wrong PINs. This account is locked for 30 minutes. "
    "Try again later, or contact HR to unlock it."
)


def set_pin(client: TestClient, pin: str = PIN, phone: str = PHONE) -> httpx.Response:
    body = {"employee_id": "EMP0001", "phone": phone, "pin": pin}
    return client.post("/api/v1/pin", json=body)


def login(client: TestClient, pin: str = PIN, employee_id: str = "EMP0001") -> httpx.Response:
    return client.post("/api/v1/login", json={"employee_id": employee_id, "pin": pin})


def me(client: TestClient) -> httpx.Response:
    return client.get("/api/v1/me")


def message(response: httpx.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["message"]


@pytest.fixture
def worker(seeded_client: TestClient) -> TestClient:
    """EMP0001 has registered and set a PIN, but is not logged in."""
    body = {"employee_id": "EMP0001", "phone": PHONE}
    assert seeded_client.post("/api/v1/register", json=body).status_code == 201
    assert set_pin(seeded_client).status_code == 204
    return seeded_client


def test_P1_U1_plain_pin_is_never_stored(worker: TestClient, db: Settings) -> None:
    assert login(worker).status_code == 200

    [(row,)] = run_sql(db, "SELECT (to_jsonb(users) - 'created_at')::text FROM users")
    assert "$argon2id$" in row
    assert f'"{PIN}"' not in row and f": {PIN}" not in row
    token = worker.cookies["xhr_session"]
    with Redis.from_url(db.redis_url.get_secret_value(), decode_responses=True) as redis:
        everything = [(key, redis.get(key)) for key in redis.scan_iter("session:*")]
    assert len(everything) == 1
    assert token not in str(everything)  # only its fingerprint
    assert "pin" not in str(everything)


def test_P1_U2_account_locks_and_unlocks_after_30_minutes(
    worker: TestClient, clock: FakeClock
) -> None:
    assert message(login(worker, "1111")) == (401, WRONG)
    assert message(login(worker, "1111")) == (401, WRONG)
    assert message(login(worker, "1111")) == (423, LOCKED)
    assert message(login(worker)) == (423, LOCKED)  # even with the correct PIN

    clock.move(minutes=29, seconds=59)
    assert message(login(worker)) == (423, LOCKED)
    clock.move(seconds=1)
    assert login(worker).status_code == 200


def test_T1_4_correct_pin_starts_the_count_again(worker: TestClient) -> None:
    for _ in range(2):
        assert [login(worker, p).status_code for p in ("1111", "1111", PIN)] == [401, 401, 200]


def test_T1_4_many_guesses_at_once_still_lock(worker: TestClient) -> None:
    with ThreadPoolExecutor(max_workers=10) as pool:
        answers = list(pool.map(lambda _: login(worker, "1111").status_code, range(10)))

    assert sorted(answers) == [401] * 2 + [423] * 8


def test_T1_4_protected_endpoint_needs_a_session(worker: TestClient) -> None:
    assert message(me(worker)) == (401, "Please log in with your PIN.")
    worker.cookies.set("xhr_session", "made-up", path="/api")
    assert me(worker).status_code == 401
    worker.cookies.clear()

    logged_in = login(worker)

    expected = {"name": "Test Employee 001", "expires_at": "2026-01-05T09:15:00Z"}
    assert (logged_in.status_code, logged_in.json()) == (200, expected)
    # The name comes from the session, whatever the request says.
    assert worker.get("/api/v1/me?employee_id=EMP0002").json() == expected


def test_T1_4_session_ends_after_15_minutes_even_if_active(
    worker: TestClient, clock: FakeClock
) -> None:
    login(worker)
    clock.move(minutes=14, seconds=59)
    assert me(worker).status_code == 200
    clock.move(seconds=1)
    assert me(worker).status_code == 401


def test_T1_4_logout_and_new_login_end_the_old_session(worker: TestClient) -> None:
    login(worker)
    first = worker.cookies["xhr_session"]
    login(worker)
    second = worker.cookies["xhr_session"]
    assert worker.post("/api/v1/logout").status_code == 204
    assert "xhr_session" not in worker.cookies

    for old_token in (first, second):  # a copied cookie is useless now
        worker.cookies.clear()
        worker.cookies.set("xhr_session", old_token, path="/api")
        assert me(worker).status_code == 401


def test_T1_4_cookie_is_protected(worker: TestClient, db: Settings) -> None:
    cookie = login(worker).headers["set-cookie"]
    for part in ("HttpOnly", "SameSite=strict", "Path=/api", "Max-Age=900"):
        assert part in cookie
    assert "Secure" not in cookie  # development uses plain HTTP

    production = db.model_copy(update={"app_env": "production"})
    with TestClient(create_app(production), base_url="https://testserver") as client:
        assert "Secure" in login(client).headers["set-cookie"]


def test_T1_4_only_our_web_app_may_send_the_cookie(worker: TestClient) -> None:
    for origin, allowed in ((WEB_ORIGIN, WEB_ORIGIN), ("https://evil.example", None)):
        response = worker.get("/api/v1/me", headers={"Origin": origin})
        assert response.headers.get("access-control-allow-origin") == allowed


def test_T1_4_login_does_not_reveal_who_is_registered(worker: TestClient) -> None:
    body = {"employee_id": "EMP0002", "phone": "0000000002"}
    worker.post("/api/v1/register", json=body)  # registered, but has no PIN

    for employee_id in ("EMP0001", "EMP0002", "EMP0003", "EMP9999", "not an id"):
        assert message(login(worker, "1111", employee_id)) == (401, WRONG)


def test_T1_4_set_pin_rules(worker: TestClient) -> None:
    assert message(set_pin(worker, "3690"))[0] == 409  # never replaces a PIN
    assert message(set_pin(worker, "3690", phone="0000000002"))[0] == 403
    assert message(set_pin(worker, "1234"))[0] == 422
    assert login(worker).status_code == 200  # the first PIN still works


def test_T1_4_admin_unlocks_an_account(worker: TestClient, db: Settings) -> None:
    for _ in range(3):
        login(worker, "1111")
    assert login(worker).status_code == 423

    assert "unlocked" in asyncio.run(admin(db, "unlock", "emp0001"))

    assert login(worker).status_code == 200


def test_T1_4_admin_resets_a_forgotten_pin(worker: TestClient, db: Settings) -> None:
    login(worker)

    assert "PIN is removed" in asyncio.run(admin(db, "reset-pin", "EMP0001"))

    assert me(worker).status_code == 401  # open sessions have ended
    assert login(worker).status_code == 401
    assert set_pin(worker, "3690").status_code == 204
    assert login(worker, "3690").status_code == 200


@pytest.mark.parametrize("employee_id", ["EMP0002", "EMP9999", "not an id"])
def test_T1_4_admin_command_needs_an_account(
    worker: TestClient, db: Settings, employee_id: str
) -> None:
    with pytest.raises(SystemExit, match="No XHR account"):
        asyncio.run(admin(db, "unlock", employee_id))


def test_T1_4_no_pin_phone_or_token_in_logs(
    seeded_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    for logger in ("httpx", "httpx2"):  # the test's own client, not our app
        caplog.set_level(logging.CRITICAL, logger=logger)
    caplog.set_level(logging.DEBUG)

    register = {"employee_id": "EMP0001", "phone": PHONE}
    seeded_client.post("/api/v1/register", json=register)
    set_pin(seeded_client, "1234")
    set_pin(seeded_client)
    for pin in ("7531", PIN):
        login(seeded_client, pin)
    token = seeded_client.cookies["xhr_session"]
    me(seeded_client)
    seeded_client.post("/api/v1/login", json={"employee_id": "EMP0001", "pin": PIN * 9})  # 422

    for result in ("set_pin result=ok", "login result=wrong_pin", "login result=ok"):
        assert result in caplog.text
    # Request IDs and times are random, so look for the PIN as a whole word.
    words = caplog.text.replace("=", " ").replace("'", " ").replace('"', " ").split()
    for private in (PIN, "7531", "1234"):
        assert private not in words
    for private in (token, "00000000", "EMP0001", "Test Employee", "$argon2"):
        assert private not in caplog.text
