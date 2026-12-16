"""T1.3: registration, against a real throwaway PostgreSQL. All people are fake."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import quote

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.db import create_engine
from tests.conftest import run_sql

DETAILS = {
    "name": "Test Employee 001",
    "company": "XHR Demo Company (fake)",
    "section": "Cutting",
}
UNKNOWN_ID = "Employee ID not found. Please check the number or contact HR."
MISMATCH = "Phone number does not match our records. Contact HR."
ID_TAKEN = "This Employee ID is already registered. Contact HR if this is not you."
PHONE_TAKEN = "This phone number is already linked to another account."
BAD_PHONE = "Please enter a valid phone number, for example 077 123 4567."


def register(client: TestClient, employee_id: str, phone: str) -> httpx.Response:
    body = {"employee_id": employee_id, "phone": phone}
    return client.post("/api/v1/register", json=body)


def assert_refused(response: httpx.Response, status: int, message: str) -> None:
    assert response.status_code == status
    assert set(response.json()) == {"error"}  # no employee data
    assert response.json()["error"]["message"] == message


def users(db: Settings) -> list[Any]:
    return run_sql(db, "SELECT employee_id, phone_number FROM users")


def test_P1_I1_registration_shows_right_details(seeded_client: TestClient, db: Settings) -> None:
    looked_up = seeded_client.get("/api/v1/employees/EMP0001/lookup")
    registered = register(seeded_client, "EMP0001", "0000000001")

    assert (looked_up.status_code, looked_up.json()) == (200, DETAILS)
    assert (registered.status_code, registered.json()) == (201, DETAILS)
    assert users(db) == [("EMP0001", "+94000000001")]


# Wrong number, a name, nothing but a space, a zero byte, and far too long.
@pytest.mark.parametrize("employee_id", ["EMP9999", "Test Employee", " ", "\x00", "9" * 40])
def test_P1_I2_unknown_id_gets_not_found_and_no_data(
    seeded_client: TestClient, db: Settings, employee_id: str
) -> None:
    path = f"/api/v1/employees/{quote(employee_id)}/lookup"
    assert_refused(seeded_client.get(path), 404, UNKNOWN_ID)
    assert_refused(register(seeded_client, employee_id, "0000000001"), 404, UNKNOWN_ID)
    assert users(db) == []


def test_P1_I5_same_employee_id_twice_is_refused(seeded_client: TestClient, db: Settings) -> None:
    assert register(seeded_client, "EMP0001", "0000000001").status_code == 201

    assert_refused(register(seeded_client, "EMP0001", "0000000001"), 409, ID_TAKEN)

    assert len(users(db)) == 1


def test_P1_I6_same_phone_twice_is_refused(seeded_client: TestClient, db: Settings) -> None:
    # HR has the same phone for two people; only the first can register.
    run_sql(db, "UPDATE employees SET phone_number='+94000000001' WHERE employee_id='EMP0002'")
    assert register(seeded_client, "EMP0001", "0000000001").status_code == 201

    assert_refused(register(seeded_client, "EMP0002", "0000000001"), 409, PHONE_TAKEN)

    assert users(db) == [("EMP0001", "+94000000001")]


def test_P1_I7_requests_at_the_same_moment_create_one_account(
    seeded_client: TestClient, db: Settings
) -> None:
    with ThreadPoolExecutor(max_workers=5) as pool:
        answers = list(
            pool.map(lambda _: register(seeded_client, "EMP0001", "0000000001"), range(5))
        )

    assert sorted(a.status_code for a in answers) == [201, 409, 409, 409, 409]
    assert len(users(db)) == 1


def test_P1_I7_request_waits_for_a_half_finished_one(
    seeded_client: TestClient, db: Settings
) -> None:
    """The same race, but with the exact timing under our control."""

    async def race() -> httpx.Response:
        engine = create_engine(db)
        async with engine.connect() as first:
            insert = "INSERT INTO users (employee_id, phone_number) VALUES "
            await first.execute(text(insert + "('EMP0001', '+94000000001')"))  # not saved yet
            second = asyncio.create_task(
                asyncio.to_thread(register, seeded_client, "EMP0001", "0000000001")
            )
            await asyncio.sleep(0.5)
            assert not second.done()  # the database makes it wait
            await first.commit()
            answer = await second
        await engine.dispose()
        return answer

    assert_refused(asyncio.run(race()), 409, ID_TAKEN)
    assert len(users(db)) == 1


def test_T1_3_phone_mismatch_is_refused(seeded_client: TestClient, db: Settings) -> None:
    run_sql(db, "UPDATE employees SET phone_number = NULL WHERE employee_id = 'EMP0003'")

    assert_refused(register(seeded_client, "EMP0001", "0000000002"), 403, MISMATCH)
    assert_refused(register(seeded_client, "EMP0003", "0000000003"), 403, MISMATCH)  # HR has none
    assert users(db) == []


def test_T1_3_wrong_phone_does_not_reveal_who_is_registered(seeded_client: TestClient) -> None:
    assert register(seeded_client, "EMP0001", "0000000001").status_code == 201

    assert_refused(register(seeded_client, "EMP0001", "0000000002"), 403, MISMATCH)


@pytest.mark.parametrize(
    "phone", ["000 000 0001", "+94 00 000 0001", "94000000001", "0094-000-000001"]
)
def test_T1_3_phone_can_be_typed_in_several_ways(
    seeded_client: TestClient, db: Settings, phone: str
) -> None:
    assert register(seeded_client, " emp0001 ", phone).status_code == 201
    assert users(db) == [("EMP0001", "+94000000001")]


@pytest.mark.parametrize("phone", ["", "hello", "123", "00000000012", "+1 000 000 0001"])
def test_T1_3_bad_phone_is_explained(seeded_client: TestClient, phone: str) -> None:
    assert_refused(register(seeded_client, "EMP0001", phone), 422, BAD_PHONE)


def test_T1_3_no_name_or_phone_in_logs(
    seeded_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    for logger in ("httpx", "httpx2"):  # the test's own client, not our app
        caplog.set_level(logging.CRITICAL, logger=logger)
    caplog.set_level(logging.DEBUG)

    seeded_client.get("/api/v1/employees/EMP0001/lookup")
    seeded_client.get("/api/v1/employees/Test Employee 001/lookup")  # a name in the ID box
    seeded_client.get("/api/v1/employees/000 000 0001/lookup")  # a phone in the ID box
    seeded_client.get("/api/v1/employees/Test Employee 001")  # no such endpoint
    for phone in ("0000000001", "0000000001", "0000000002"):
        register(seeded_client, "EMP0001", phone)

    assert "GET /api/v1/employees/{employee_id}/lookup 200" in caplog.text
    for result in ("ok", "id_registered", "phone_mismatch"):
        assert f"registration result={result}" in caplog.text
    for private in ("Test Employee", "EMP0001", "00000000", "000 000"):
        assert private not in caplog.text
