"""Connects the contract tests to each adapter, and fills the HR system with known data.

To test a new adapter (MCP in Phase 7), add it to ADAPTERS. test_hr_system.py stays the same.
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any, Protocol

import pytest

from app.adapters.hr.interface import HRSystem
from app.adapters.hr.postgres import PostgresHRSystem
from app.core.config import Settings
from app.core.db import create_engine
from tests.conftest import run_sql
from tools.seed_employees import seed

Question = Callable[[HRSystem], Awaitable[Any]]


class Ask(Protocol):
    """Ask one question while `employee_id` is logged in."""

    def __call__(self, question: Question, employee_id: str = "EMP0001") -> Any: ...


@asynccontextmanager
async def postgres(settings: Settings, employee_id: str) -> AsyncIterator[HRSystem]:
    engine = create_engine(settings)
    try:
        yield PostgresHRSystem(engine, employee_id)
    finally:
        await engine.dispose()


# Adapter name -> how to open it for the logged-in employee.
ADAPTERS: dict[str, Callable[[Settings, str], AbstractAsyncContextManager[HRSystem]]] = {
    "postgres": postgres
}

# Pay rules: decision 0010. EMP0001 has a basic pay of 30,020 (150.10 an hour), EMP0002 40,000.
# October and November are published, December is not.
ROWS = [
    "shifts VALUES (1, 'Morning', '06:00', '14:00'), (2, 'Night', '22:00', '06:00')",
    # 2026-12-20 is a Sunday without a shift.
    "shift_roster VALUES ('EMP0001', '2026-12-17', 1), ('EMP0001', '2026-12-18', 2),"
    " ('EMP0001', '2026-12-19', 2), ('EMP0001', '2026-12-21', 1), ('EMP0002', '2026-12-18', 1),"
    " ('EMP0003', '2026-11-30', 2), ('EMP0003', '2026-12-02', 1)",
    "attendance VALUES"
    " ('EMP0001', '2026-10-31', 'present', NULL, '2026-10-31 06:00+0530', '2026-10-31 18:00+0530'),"
    " ('EMP0001', '2026-11-02', 'present', NULL, '2026-11-02 06:00+0530', '2026-11-02 16:30+0530'),"
    " ('EMP0001', '2026-11-30', 'present', NULL, '2026-11-30 06:00+0530', '2026-11-30 15:00+0530'),"
    " ('EMP0001', '2026-12-14', 'absent', NULL, NULL, NULL),"
    " ('EMP0001', '2026-12-15', 'leave', 'sick', NULL, NULL),"
    " ('EMP0001', '2026-12-16', 'present', NULL, '2026-12-16 05:55+0530', '2026-12-16 14:05+0530'),"
    " ('EMP0001', '2026-12-17', 'present', NULL, '2026-12-17 05:58+0530', NULL),"
    " ('EMP0002', '2026-11-02', 'present', NULL, '2026-11-02 06:00+0530', '2026-11-02 18:00+0530'),"
    " ('EMP0002', '2026-12-01', 'present', NULL, '2026-12-01 06:00+0530', '2026-12-01 15:00+0530'),"
    " ('EMP0002', '2026-12-15', 'absent', NULL, NULL, NULL),"
    # A night shift from the last day of November into December, with 1 hour of OT.
    " ('EMP0003', '2026-11-30', 'present', NULL, '2026-11-30 21:55+0530', '2026-12-01 07:05+0530')",
    "leave_balances VALUES ('EMP0001', 2026, 'sick', 7, 1), ('EMP0001', 2026, 'annual', 14, 14),"
    " ('EMP0001', 2026, 'casual', 7, 0), ('EMP0002', 2026, 'annual', 14, 3)",
    # November of EMP0001: 2.5 + 1 = 3.5 hours, 562.88 + 225.15 = 788.03.
    "ot_records VALUES ('EMP0001', '2026-10-31', 4, 150.10, 900.60),"
    " ('EMP0001', '2026-11-02', 2.5, 150.10, 562.88),"
    " ('EMP0001', '2026-11-30', 1, 150.10, 225.15),"
    " ('EMP0002', '2026-11-02', 4, 200, 1200), ('EMP0002', '2026-12-01', 1, 200, 300),"
    " ('EMP0003', '2026-11-30', 1, 200, 300)",
    "payroll_runs VALUES (1, '2026-10-01', '2026-11-01'), (2, '2026-11-01', '2026-12-01'),"
    " (3, '2026-12-01', NULL)",
    "payslips VALUES (1, 'EMP0001', 1, 30920.60, 2401.60, 28519.00),"
    " (2, 'EMP0001', 2, 30808.03, 4401.60, 26406.43),"
    " (3, 'EMP0001', 3, 30020, 2401.60, 27618.40),"
    " (4, 'EMP0002', 2, 41200, 3200, 38000)",
    "payslip_lines VALUES (1, 'basic', 'earning', 30020), (1, 'overtime', 'earning', 900.60),"
    " (1, 'epf_employee', 'deduction', 2401.60),"
    " (2, 'overtime', 'earning', 788.03), (2, 'epf_employee', 'deduction', 2401.60),"
    " (2, 'advance', 'deduction', 2000), (2, 'basic', 'earning', 30020),"
    " (3, 'basic', 'earning', 30020), (3, 'epf_employee', 'deduction', 2401.60),"
    " (4, 'basic', 'earning', 40000), (4, 'overtime', 'earning', 1200),"
    " (4, 'epf_employee', 'deduction', 3200)",
    "epf_etf_ledger VALUES ('EMP0001', 1, 30020, 2401.60, 3602.40, 900.60),"
    " ('EMP0001', 2, 30020, 2401.60, 3602.40, 900.60),"
    " ('EMP0001', 3, 30020, 2401.60, 3602.40, 900.60),"
    " ('EMP0002', 2, 40000, 3200, 4800, 1200)",
    # EMP0003 is new: an opening balance, but no payroll month yet.
    "epf_opening_balances VALUES ('EMP0001', '2026-10-01', 100000),"
    " ('EMP0002', '2026-10-01', 50000), ('EMP0003', '2026-12-01', 0)",
    "etf_opening_balances VALUES ('EMP0001', '2026-10-01', 15000),"
    " ('EMP0002', '2026-10-01', 7000), ('EMP0003', '2026-12-01', 0)",
]


def add_hr_data(settings: Settings) -> None:
    """The 50 fake employees and ROWS."""
    asyncio.run(seed(settings))
    for row in ROWS:
        run_sql(settings, f"INSERT INTO {row}")


@pytest.fixture(params=ADAPTERS)
def ask(request: pytest.FixtureRequest, db: Settings) -> Ask:
    """Ask the adapter one question: ask(lambda hr: hr.get_payslip("EMP0001", AS_OF))."""
    add_hr_data(db)

    async def run(question: Question, employee_id: str) -> Any:
        async with ADAPTERS[request.param](db, employee_id) as hr:
            return await question(hr)

    def ask_one(question: Question, employee_id: str = "EMP0001") -> Any:
        return asyncio.run(run(question, employee_id))

    return ask_one
