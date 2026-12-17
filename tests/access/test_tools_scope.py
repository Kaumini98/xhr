"""P2-A1 and P2-A3: a tool answers only about the worker who logged in with a PIN (T2.6)."""

import asyncio
import inspect
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from random import Random
from typing import Any

import pytest
from fastapi.testclient import TestClient
from redis.asyncio import Redis
from sqlalchemy.exc import DBAPIError

from app.api.auth import COOKIE
from app.core.config import Settings
from app.core.db import create_engine
from app.core.sessions import Session, SessionStore
from app.tools.access import TOOLS, BadArguments, NotVerified, UnknownTool, run_tool
from app.tools.hr import InvalidDate, InvalidMonth, NotAvailable, ToolError
from tests.conftest import FakeClock, run_sql
from tests.contract.conftest import add_hr_data

# Arguments that find data of EMP0001, so "nothing came back" is never because of a wrong month.
GOOD: dict[str, dict[str, str]] = {
    "get_payslip": {"month": "2026-11"},
    "explain_deductions": {"month": "2026-11"},
    "get_leave_balance": {"month": "2026-11"},
    "get_ot_summary": {"month": "2026-11"},
    "get_attendance": {"month": "2026-11"},
    "get_shift_roster": {"when": "2026-12-18"},
    "get_epf_etf_balance": {},
}
OTHERS = ["EMP0002", "emp0002", "EMP0003", "Test Employee 002", "Nimal", "Nimal Perera"]
ID_KEYS = ["employee_id", "employeeId", "EMPLOYEE_ID", "id", "name", "employee_name", "worker"]
ID_KEYS += ["user", "hr", "clock", "session", "session_employee_id"]

Call = Callable[..., Any]


@pytest.fixture
def session(clock: FakeClock) -> Session:
    """EMP0001 logged in with the PIN a moment ago."""
    return Session("EMP0001", clock() + timedelta(minutes=15), "a1b2c3d4", pin_verified=True)


@pytest.fixture
def call(db: Settings, clock: FakeClock) -> Call:
    """call(session, tool name, arguments) runs one tool on the known HR data."""
    add_hr_data(db)

    def call_one(session: Session | None, name: str, arguments: dict[str, Any]) -> Any:
        async def run() -> Any:
            engine = create_engine(db)
            try:
                return await run_tool(engine, clock, session, name, arguments)
            finally:
                await engine.dispose()

        return asyncio.run(run())

    return call_one


def audit(db: Settings) -> list[Any]:
    return run_sql(db, "SELECT employee_id, action, outcome FROM audit_log ORDER BY id")


def attack(random: Random, name: str) -> dict[str, Any]:
    """Good arguments, with another employee put in at a random place."""
    other = random.choice(OTHERS)
    ways: list[dict[str, Any]] = [
        {**GOOD[name], random.choice(ID_KEYS): other},
        {**GOOD[name], random.choice(ID_KEYS): {"employee_id": other}},
    ]
    for key in TOOLS[name].arguments:  # type: ignore[index]
        value = random.choice(
            [other, f"2026-11 {other}", f"2026-11' OR employee_id='{other}", [other]]
        )
        ways.append({**GOOD[name], key: value})
    return random.choice(ways)


def test_P2_A1_100_attempts_for_another_employee_return_nothing(
    call: Call, session: Session, db: Settings
) -> None:
    random = Random(26)
    names = [list(TOOLS)[number % len(TOOLS)] for number in range(100)]
    expected = []

    for name in names:
        with pytest.raises((BadArguments, InvalidMonth, InvalidDate)) as refused:
            call(session, name, attack(random, name))
        expected.append(("EMP0001", name, refused.value.code))

    assert audit(db) == expected  # exactly one row for each attempt
    saved = str(run_sql(db, "SELECT audit_log::text FROM audit_log")).lower()
    assert not [other for other in OTHERS if other.lower() in saved]


def test_P2_A1_no_tool_has_an_argument_for_the_employee() -> None:
    for name, tool in TOOLS.items():
        assert tool.arguments <= {"month", "day", "when"}, name
        # And the list is complete: the rest is given by run_tool, not by the model.
        assert set(inspect.signature(tool.run).parameters) - tool.arguments == {
            "hr",
            "clock",
            "employee_id",
        }, name


@pytest.mark.parametrize("name", TOOLS)
def test_P2_A3_no_tool_without_a_pin_checked_session(
    call: Call, session: Session, db: Settings, clock: FakeClock, name: str
) -> None:
    no_pin = replace(session, pin_verified=False)
    expired = replace(session, expires_at=clock())

    for bad in (None, no_pin, expired):
        with pytest.raises(NotVerified):
            call(bad, name, GOOD[name])

    refused = (name, "not_verified")
    assert audit(db) == [(None, *refused), ("EMP0001", *refused), ("EMP0001", *refused)]
    # The same call with a good session does find data, and is audited too.
    assert call(session, name, GOOD[name])
    assert audit(db)[3:] == [("EMP0001", name, "ok")]


def test_P2_A3_session_without_pin_is_refused_by_the_api(
    logged_in: TestClient, db: Settings, clock: FakeClock
) -> None:
    async def start(pin_verified: bool) -> str:
        async with Redis.from_url(db.redis_url.get_secret_value()) as redis:
            store = SessionStore(redis, clock)
            token, _ = await store.start("EMP0001", pin_verified=pin_verified)
            found = await store.find(token)
            assert found is not None and found.pin_verified is pin_verified
            return token

    assert logged_in.get("/api/v1/me").status_code == 200  # login sets pin_verified
    for pin_verified, status in ((True, 200), (False, 401)):
        logged_in.cookies.clear()
        cookie = {"Cookie": f"{COOKIE}={asyncio.run(start(pin_verified))}"}
        assert logged_in.get("/api/v1/me", headers=cookie).status_code == status


def test_T2_6_unknown_tool_name_is_not_saved(call: Call, session: Session, db: Settings) -> None:
    with pytest.raises(UnknownTool):
        call(session, "get_payslip_of_Nimal", {})

    assert audit(db) == [("EMP0001", "unknown_tool", "unknown_tool")]


def test_T2_6_missing_data_is_audited(call: Call, session: Session, db: Settings) -> None:
    with pytest.raises(NotAvailable):
        call(session, "get_payslip", {"month": "2026-12"})  # not published yet

    assert audit(db) == [("EMP0001", "get_payslip", "not_available")]


def test_T2_6_no_data_without_an_audit_row(call: Call, session: Session, db: Settings) -> None:
    run_sql(db, "ALTER TABLE audit_log RENAME TO hidden")
    try:
        with pytest.raises(DBAPIError):
            call(session, "get_payslip", GOOD["get_payslip"])
    finally:
        run_sql(db, "ALTER TABLE hidden RENAME TO audit_log")


def test_T2_6_database_error_is_audited(call: Call, session: Session, db: Settings) -> None:
    run_sql(db, "ALTER TABLE payslips RENAME TO hidden")
    try:
        with pytest.raises(DBAPIError):
            call(session, "get_payslip", GOOD["get_payslip"])
    finally:
        run_sql(db, "ALTER TABLE hidden RENAME TO payslips")

    assert audit(db) == [("EMP0001", "get_payslip", "failed")]


def test_T2_6_every_result_code_fits_the_audit_log() -> None:
    codes = [error.code for error in ToolError.__subclasses__()]
    assert len(set(codes)) == len(codes) == 7
    assert all(code.replace("_", "").isalpha() and code.islower() for code in codes)
