"""T2.1 and T2.2: the HR tables match the diagram and refuse wrong data.

Uses a real, throwaway PostgreSQL 16 (needs Docker). All people and amounts are made up.
"""

import asyncio
import re
from decimal import Decimal

import pytest
from alembic import command
from sqlalchemy import DateTime
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.models import Base
from tests.conftest import ROOT, alembic_config, run_sql
from tools.seed_employees import seed

# One correct day and month for EMP0001, with the pay rules of decision 0010: the hourly rate is
# 30020 / 200 = 150.10, and EPF and ETF are on the basic pay only.
GOOD_ROWS = [
    "shifts VALUES (1, 'Day', '07:30', '16:30'), (2, 'Night', '22:00', '06:00')",
    "shift_roster VALUES ('EMP0001', '2026-11-02', 1)",
    "attendance VALUES ('EMP0001', '2026-11-02', 'present', NULL,"
    " '2026-11-02 07:30+0530', '2026-11-02 19:00+0530')",
    "attendance VALUES ('EMP0001', '2026-11-03', 'leave', 'sick', NULL, NULL)",
    "attendance VALUES ('EMP0001', '2026-11-04', 'absent', NULL, NULL, NULL)",
    "leave_balances VALUES ('EMP0001', 2026, 'annual', 14, 14), ('EMP0001', 2026, 'sick', 7, 1)",
    # 2.5 x 150.10 x 1.5 = 562.875, so half a cent is rounded up.
    "ot_records VALUES ('EMP0001', '2026-11-02', 2.5, 150.10, 562.88)",
    "payroll_runs VALUES (1, '2026-11-01', now()), (2, '2026-12-01', NULL)",
    "payslips VALUES (1, 'EMP0001', 1, 30582.88, 4401.60, 26181.28)",
    "payslip_lines VALUES (1, 'basic', 'earning', 30020), (1, 'overtime', 'earning', 562.88),"
    " (1, 'epf_employee', 'deduction', 2401.60), (1, 'advance', 'deduction', 2000)",
    "epf_etf_ledger VALUES ('EMP0001', 1, 30020, 2401.60, 3602.40, 900.60)",
    "epf_opening_balances VALUES ('EMP0001', '2026-11-01', 100000)",
    "etf_opening_balances VALUES ('EMP0001', '2026-11-01', 15000)",
]

# The rule that must refuse the row, and the row.
BAD_ROWS = [
    ("uq_shifts_name", "shifts VALUES (3, 'Day', '08:00', '17:00')"),
    ("ck_shifts_has_length", "shifts VALUES (3, 'Empty', '08:00', '08:00')"),
    ("pk_shift_roster", "shift_roster VALUES ('EMP0001', '2026-11-02', 2)"),
    ("fk_shift_roster_employee_id", "shift_roster VALUES ('EMP9999', '2026-11-02', 1)"),
    ("fk_shift_roster_shift_id", "shift_roster VALUES ('EMP0001', '2026-11-03', 9)"),
    ("pk_attendance", "attendance VALUES ('EMP0001', '2026-11-02', 'absent')"),
    ("fk_attendance_employee_id", "attendance VALUES ('EMP9999', '2026-11-02', 'absent')"),
    ("ck_attendance_status_known", "attendance VALUES ('EMP0001', '2026-11-05', 'late')"),
    (
        "ck_attendance_leave_type_known",
        "attendance VALUES ('EMP0001', '2026-11-05', 'leave', 'holiday')",
    ),
    ("ck_attendance_leave_type_only", "attendance VALUES ('EMP0001', '2026-11-05', 'leave')"),
    ("ck_attendance_check_in_only", "attendance VALUES ('EMP0001', '2026-11-05', 'present')"),
    (
        "ck_attendance_check_out_after",
        "attendance VALUES ('EMP0001', '2026-11-05', 'present', NULL,"
        " '2026-11-05 07:30+0530', '2026-11-05 07:00+0530')",
    ),
    ("pk_leave_balances", "leave_balances VALUES ('EMP0001', 2026, 'sick', 7, 2)"),
    ("fk_leave_balances_employee_id", "leave_balances VALUES ('EMP9999', 2026, 'sick', 7, 0)"),
    ("ck_leave_balances_leave_type", "leave_balances VALUES ('EMP0001', 2026, 'other', 7, 0)"),
    ("ck_leave_balances_entitled", "leave_balances VALUES ('EMP0001', 2026, 'casual', 8, 0)"),
    ("ck_leave_balances_taken", "leave_balances VALUES ('EMP0001', 2027, 'annual', 14, 15)"),
    ("ck_leave_balances_taken", "leave_balances VALUES ('EMP0001', 2027, 'annual', 14, -1)"),
    ("fk_ot_records_employee_id", "ot_records VALUES ('EMP0001', '2026-11-05', 1, 100, 150)"),
    ("ck_ot_records_hours", "ot_records VALUES ('EMP0001', '2026-11-04', 0, 100, 0)"),
    ("ck_ot_records_hourly_rate", "ot_records VALUES ('EMP0001', '2026-11-04', 1, 0, 0)"),
    ("ck_ot_records_amount", "ot_records VALUES ('EMP0001', '2026-11-04', 1, 100, 100)"),
    ("uq_payroll_runs_month", "payroll_runs VALUES (3, '2026-11-01')"),
    ("ck_payroll_runs_month", "payroll_runs VALUES (3, '2026-10-15')"),
    ("uq_payslips_employee_id", "payslips VALUES (2, 'EMP0001', 1, 100, 0, 100)"),
    ("fk_payslips_employee_id", "payslips VALUES (2, 'EMP9999', 1, 100, 0, 100)"),
    ("fk_payslips_payroll_run_id", "payslips VALUES (2, 'EMP0001', 9, 100, 0, 100)"),
    ("ck_payslips_net_is_correct", "payslips VALUES (2, 'EMP0001', 2, 100, 10, 100)"),
    ("ck_payslips_not_negative", "payslips VALUES (2, 'EMP0001', 2, 100, 110, -10)"),
    ("pk_payslip_lines", "payslip_lines VALUES (1, 'basic', 'earning', 1)"),
    ("fk_payslip_lines_payslip_id", "payslip_lines VALUES (9, 'basic', 'earning', 1)"),
    ("ck_payslip_lines_code", "payslip_lines VALUES (1, 'meals', 'earning', 1)"),
    ("ck_payslip_lines_code", "payslip_lines VALUES (1, 'other', 'deduction', 1)"),
    ("ck_payslip_lines_amount", "payslip_lines VALUES (1, 'meals', 'deduction', 0)"),
    ("pk_epf_etf_ledger", "epf_etf_ledger VALUES ('EMP0001', 1, 100, 8, 12, 3)"),
    ("fk_epf_etf_ledger_employee_id", "epf_etf_ledger VALUES ('EMP0001', 2, 100, 8, 12, 3)"),
    ("ck_epf_etf_ledger_epf_wages", "epf_etf_ledger VALUES ('EMP0001', 2, 0, 0, 0, 0)"),
    ("ck_epf_etf_ledger_epf_employee", "epf_etf_ledger VALUES ('EMP0001', 2, 100, 9, 12, 3)"),
    ("ck_epf_etf_ledger_epf_employer", "epf_etf_ledger VALUES ('EMP0001', 2, 100, 8, 13, 3)"),
    ("ck_epf_etf_ledger_etf_employer", "epf_etf_ledger VALUES ('EMP0001', 2, 100, 8, 12, 4)"),
    ("pk_epf_opening_balances", "epf_opening_balances VALUES ('EMP0001', '2026-12-01', 1)"),
    ("fk_epf_opening_balances", "epf_opening_balances VALUES ('EMP9999', '2026-11-01', 1)"),
    ("ck_epf_opening_balances", "epf_opening_balances VALUES ('EMP0002', '2026-11-01', -1)"),
    ("pk_etf_opening_balances", "etf_opening_balances VALUES ('EMP0001', '2026-12-01', 1)"),
    ("fk_etf_opening_balances", "etf_opening_balances VALUES ('EMP9999', '2026-11-01', 1)"),
    ("ck_etf_opening_balances", "etf_opening_balances VALUES ('EMP0002', '2026-11-01', -1)"),
]


def add_good_rows(db: Settings) -> None:
    asyncio.run(seed(db))
    for row in GOOD_ROWS:
        run_sql(db, f"INSERT INTO {row}")


def test_T2_1_erd_matches_the_tables() -> None:
    document = (ROOT / "docs" / "data-model.md").read_text(encoding="utf-8")
    boxes = re.findall(r"^    (\w+) \{\n(.*?)^    \}", document, re.DOTALL | re.MULTILINE)
    diagram = {name: [line.split()[1] for line in body.splitlines()] for name, body in boxes}
    lines = re.findall(r"^    (\w+) \|\|--o[{|] (\w+) :", document, re.MULTILINE)

    tables = Base.metadata.tables
    assert diagram == {name: [column.name for column in t.columns] for name, t in tables.items()}
    assert sorted(lines) == sorted(
        (rule.referred_table.name, name)
        for name, t in tables.items()
        for rule in t.foreign_key_constraints
    )


def test_T2_2_good_rows_are_accepted(db: Settings) -> None:
    add_good_rows(db)

    assert run_sql(db, "SELECT gross, net FROM payslips") == [
        (Decimal("30582.88"), Decimal("26181.28"))
    ]
    assert run_sql(db, "SELECT hours, amount FROM ot_records") == [
        (Decimal("2.50"), Decimal("562.88"))
    ]


def test_T2_2_database_refuses_bad_rows(db: Settings) -> None:
    add_good_rows(db)

    for broken_rule, row in BAD_ROWS:
        with pytest.raises(IntegrityError, match=broken_rule):
            run_sql(db, f"INSERT INTO {row}")


def test_T2_2_no_float_columns() -> None:
    types = {str(c.type) for t in Base.metadata.tables.values() for c in t.columns}

    assert not {name for name in types if re.search("FLOAT|REAL|DOUBLE", name)}


def test_T2_4_timestamps_keep_their_time_zone_and_connections_use_utc(db: Settings) -> None:
    columns = [c for t in Base.metadata.tables.values() for c in t.columns]
    moments = [c for c in columns if isinstance(c.type, DateTime)]
    assert moments and all(c.type.timezone for c in moments)

    # Even if the database itself is set to another time zone.
    run_sql(db, "ALTER DATABASE xhr SET timezone = 'America/New_York'")
    try:
        assert run_sql(db, "SHOW timezone") == [("UTC",)]
    finally:
        run_sql(db, "ALTER DATABASE xhr RESET timezone")


def test_T2_2_old_data_survives(db: Settings) -> None:
    config = alembic_config(db)
    command.downgrade(config, "0004")
    asyncio.run(seed(db))
    before = run_sql(db, "SELECT * FROM employees ORDER BY employee_id")

    command.upgrade(config, "head")

    assert len(before) == 50
    assert run_sql(db, "SELECT * FROM employees ORDER BY employee_id") == before
