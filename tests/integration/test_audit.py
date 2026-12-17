"""P1-I4: every registration, PIN check and lockout writes an audit row (T1.8)."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import DBAPIError

from app.admin import run as admin
from app.core.config import Settings
from tests.conftest import PIN, FakeClock, run_sql


def post(client: TestClient, endpoint: str, **body: str) -> int:
    return client.post(f"/api/v1/{endpoint}", json=body).status_code


def audit(db: Settings, skip: int = 0) -> list[Any]:
    sql = "SELECT actor, employee_id, action, outcome FROM audit_log ORDER BY id OFFSET :skip"
    return run_sql(db, sql, skip=skip)


def test_P1_I4_every_registration_result_is_audited(
    seeded_client: TestClient, db: Settings
) -> None:
    run_sql(db, "UPDATE employees SET phone_number='+94000000001' WHERE employee_id='EMP0002'")
    tries = [
        ("EMP0001", "hello", "bad_phone"),
        ("EMP0001", "0000000009", "phone_mismatch"),
        (" emp0001 ", "0000000001", "ok"),
        ("EMP0001", "0000000001", "id_registered"),
        ("EMP0002", "0000000001", "phone_registered"),
        ("EMP9999", "0000000001", "unknown_id"),
    ]
    for employee_id, phone, _ in tries:
        post(seeded_client, "register", employee_id=employee_id, phone=phone)

    ids = ["EMP0001"] * 4 + ["EMP0002", None]
    results = [result for _, _, result in tries]
    assert audit(db) == [("worker", i, "register", r) for i, r in zip(ids, results, strict=True)]
    assert run_sql(db, "SELECT count(*) FROM audit_log WHERE now() - at < '1 minute'") == [(6,)]


def test_P1_I4_every_set_pin_result_is_audited(seeded_client: TestClient, db: Settings) -> None:
    account = {"employee_id": "EMP0001", "phone": "0000000001"}
    post(seeded_client, "pin", **account, pin=PIN)
    post(seeded_client, "register", **account)
    for pin in ("12", "1234", PIN, "3690"):
        post(seeded_client, "pin", **account, pin=pin)
    post(seeded_client, "pin", employee_id="EMP0001", phone="hello", pin=PIN)

    results = [row[3] for row in audit(db) if row[:3] == ("worker", "EMP0001", "set_pin")]
    assert results == ["no_account", "bad_pin", "easy_pin", "ok", "pin_exists", "bad_phone"]


def test_P1_I4_login_lockout_admin_and_logout_are_audited(
    worker: TestClient, db: Settings, clock: FakeClock
) -> None:
    before = len(audit(db))
    for pin in ("1111", "1111", "1111", PIN):  # the 4th try meets the lock
        post(worker, "login", employee_id="EMP0001", pin=pin)
    asyncio.run(admin(db, "unlock", "emp0001"))
    post(worker, "login", employee_id="EMP0001", pin=PIN)
    post(worker, "logout")
    post(worker, "logout")  # nobody is logged in: no row
    post(worker, "login", employee_id="EMP0001", pin=PIN)
    clock.move(minutes=15)
    post(worker, "logout")  # the session had already ended: no row
    asyncio.run(admin(db, "reset-pin", "EMP0001"))
    with pytest.raises(SystemExit):
        asyncio.run(admin(db, "unlock", "EMP9999"))

    assert audit(db, skip=before) == [
        ("worker", "EMP0001", "login", "wrong_pin"),
        ("worker", "EMP0001", "login", "wrong_pin"),
        ("worker", "EMP0001", "lockout", "ok"),
        ("worker", "EMP0001", "login", "locked"),
        ("worker", "EMP0001", "login", "locked"),
        ("admin", "EMP0001", "unlock", "ok"),
        ("worker", "EMP0001", "login", "ok"),
        ("worker", "EMP0001", "logout", "ok"),
        ("worker", "EMP0001", "login", "ok"),
        ("admin", "EMP0001", "reset_pin", "ok"),
        ("admin", None, "unlock", "unknown_id"),
    ]


def test_P1_I4_many_guesses_at_once_give_one_lockout_row(worker: TestClient, db: Settings) -> None:
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(
            pool.map(lambda _: post(worker, "login", employee_id="EMP0001", pin="1111"), range(10))
        )

    actions = [row[2] for row in audit(db)]
    assert (actions.count("login"), actions.count("lockout")) == (10, 1)


def test_P1_I4_private_text_typed_as_employee_id_is_not_saved(
    seeded_client: TestClient, db: Settings
) -> None:
    for typed in ("0000000001", PIN, "TEST", "Test Employee 001", "\x00"):
        post(seeded_client, "register", employee_id=typed, phone="0000000001")
        post(seeded_client, "login", employee_id=typed, pin=PIN)

    assert len(audit(db)) == 10
    assert {row[1] for row in audit(db)} == {None}


@pytest.mark.parametrize(
    "sql", ["UPDATE audit_log SET outcome = 'ok'", "DELETE FROM audit_log", "TRUNCATE audit_log"]
)
def test_P1_I4_audit_rows_cannot_be_changed_or_removed(
    worker: TestClient, db: Settings, sql: str
) -> None:
    before = audit(db)
    assert before

    with pytest.raises(DBAPIError, match="audit_log is append-only"):
        run_sql(db, sql)

    assert audit(db) == before


def test_P1_I4_no_account_without_an_audit_row(seeded_client: TestClient, db: Settings) -> None:
    run_sql(db, "ALTER TABLE audit_log RENAME TO hidden")  # now no audit row can be saved
    try:
        status = post(seeded_client, "register", employee_id="EMP0001", phone="0000000001")
    finally:
        run_sql(db, "ALTER TABLE hidden RENAME TO audit_log")

    assert status == 500
    assert run_sql(db, "SELECT count(*) FROM users") == [(0,)]
