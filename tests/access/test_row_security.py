"""P2-A2: PostgreSQL itself hides the rows of other employees (T2.6, decision 0011).

These queries have no WHERE on purpose: they act like a mistake in our code.
"""

import asyncio
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import Settings
from app.core.db import create_engine
from app.core.models import Base
from tests.conftest import run_sql
from tests.contract.conftest import add_hr_data

# Every table of the data model must be in exactly one of these two lists, so a new table with
# personal data cannot be forgotten.
OWNER_OF_ROW = dict.fromkeys(
    ["shift_roster", "attendance", "leave_balances", "ot_records", "payslips"]
    + ["epf_etf_ledger", "epf_opening_balances", "etf_opening_balances"],
    "employee_id",
)
OWNER_OF_ROW["payslip_lines"] = (
    "(SELECT employee_id FROM payslips WHERE payslips.id = payslip_lines.payslip_id)"
)
NOT_PROTECTED = {"companies", "sections", "shifts", "payroll_runs"}  # no employee data
NOT_PROTECTED |= {"employees", "users", "audit_log"}  # known limit, see decision 0011


def as_app(settings: Settings, sql: str, who: str | None = None) -> list[Any]:
    """Run one query as xhr_app, while `who` is logged in."""

    async def run() -> list[Any]:
        engine = create_engine(settings)
        try:
            async with engine.begin() as conn:
                if who is not None:
                    set_who = text("SELECT set_config('app.employee_id', :who, true)")
                    await conn.execute(set_who, {"who": who})
                result = await conn.execute(text(sql))
                return [tuple(row) for row in result] if result.returns_rows else []
        finally:
            await engine.dispose()

    return asyncio.run(run())


def test_P2_A2_query_without_where_shows_only_own_rows(db: Settings) -> None:
    add_hr_data(db)
    assert set(Base.metadata.tables) == set(OWNER_OF_ROW) | NOT_PROTECTED

    for table, owner in OWNER_OF_ROW.items():
        everyone = run_sql(db, f"SELECT {owner} FROM {table}")
        own = [row for row in everyone if row == ("EMP0001",)]
        assert 0 < len(own) < len(everyone), f"{table} needs rows of two employees"

        assert as_app(db, f"SELECT {owner} FROM {table}", who="EMP0001") == own, table
        for nobody in (None, "", "EMP9999", "%"):
            assert as_app(db, f"SELECT * FROM {table}", who=nobody) == [], table


def test_P2_A2_the_app_role_has_no_way_around(db: Settings) -> None:
    flags = "rolsuper, rolbypassrls, rolcreaterole, rolcreatedb"
    assert as_app(db, f"SELECT current_user, {flags} FROM pg_roles WHERE rolname = user") == [
        ("xhr_app", False, False, False, False)
    ]
    owned = "SELECT tablename FROM pg_tables WHERE tableowner = 'xhr_app'"
    assert run_sql(db, owned) == []
    member_of = "SELECT 1 FROM pg_auth_members WHERE member = 'xhr_app'::regrole"
    assert run_sql(db, member_of) == []


@pytest.mark.parametrize(
    "sql",
    [
        "ALTER TABLE payslips DISABLE ROW LEVEL SECURITY",
        "DROP POLICY own_rows ON payslips",
        "SET ROLE xhr",
        "SELECT * FROM audit_log",
        "DELETE FROM users",
        "UPDATE payslips SET gross = 0",
        "INSERT INTO leave_balances VALUES ('EMP0001', 2026, 'sick', 7, 0)",
        "UPDATE employees SET phone_number = NULL",
    ],
)
def test_P2_A2_the_database_refuses_other_commands(db: Settings, sql: str) -> None:
    with pytest.raises(DBAPIError, match="permission denied|must be owner"):
        as_app(db, sql, who="EMP0001")


def test_P2_A2_the_next_query_on_the_same_connection_starts_empty(db: Settings) -> None:
    """The app reuses connections, so one worker's ID must not stay behind for the next."""
    add_hr_data(db)

    async def run() -> tuple[Any, Any]:
        engine = create_engine(db)
        count = text("SELECT count(*) FROM payslips")
        try:
            async with engine.connect() as conn:
                async with conn.begin():
                    await conn.execute(text("SELECT set_config('app.employee_id','EMP0001',true)"))
                    first = await conn.scalar(count)
                async with conn.begin():
                    return first, await conn.scalar(count)
        finally:
            await engine.dispose()

    assert asyncio.run(run()) == (3, 0)
