"""T2.3 and P2-I1: the fake HR data agrees with itself, for every employee.

Uses a real, throwaway PostgreSQL 16 (needs Docker). Your own database is never touched.
"""

import asyncio
import re
from datetime import date, timedelta

import pytest

from app.core.clock import SRI_LANKA
from app.core.config import Settings
from data.generate import generate, make_rows
from tests.conftest import run_sql
from tools.seed_employees import seed

AS_OF = date(2026, 12, 17)

# Payslips with their month and one column for each kind of line (0 if there is no such line).
PAY = """
WITH pay AS (
    SELECT p.*, r.month,
        coalesce(sum(l.amount) FILTER (WHERE l.line_type = 'earning'), 0) AS earnings,
        coalesce(sum(l.amount) FILTER (WHERE l.line_type = 'deduction'), 0) AS deductions,
        coalesce(sum(l.amount) FILTER (WHERE l.code = 'basic'), 0) AS basic,
        coalesce(sum(l.amount) FILTER (WHERE l.code = 'overtime'), 0) AS overtime,
        coalesce(sum(l.amount) FILTER (WHERE l.code = 'epf_employee'), 0) AS epf,
        coalesce(sum(l.amount) FILTER (WHERE l.code = 'advance'), 0) AS advance
    FROM payslips p JOIN payroll_runs r ON r.id = p.payroll_run_id
    LEFT JOIN payslip_lines l ON l.payslip_id = p.id
    GROUP BY p.id, r.month
), ot AS (
    SELECT employee_id, date_trunc('month', work_date)::date AS month,
        sum(hours) AS hours, sum(amount) AS amount
    FROM ot_records GROUP BY 1, 2
)
"""

# Each query finds the employees that break a rule, so a good result is always "nobody".
CHECKS = {
    "attendance_matches_roster": """
        SELECT coalesce(a.employee_id, s.employee_id)
        FROM (SELECT * FROM shift_roster WHERE work_date < :as_of) s
        FULL JOIN attendance a USING (employee_id, work_date)
        WHERE a.employee_id IS NULL OR s.employee_id IS NULL""",
    # Every full half hour after the end of the shift is OT, and nothing else is.
    "ot_matches_check_out": """
        SELECT a.employee_id FROM attendance a
        JOIN shift_roster r USING (employee_id, work_date) JOIN shifts s ON s.id = r.shift_id
        LEFT JOIN ot_records o USING (employee_id, work_date)
        WHERE a.status = 'present' AND coalesce(o.hours, 0) IS DISTINCT FROM floor(
            extract(epoch FROM a.check_out - (work_date + s.ends_at
                + CASE WHEN s.ends_at < s.starts_at THEN interval '1 day' ELSE interval '0' END
            ) AT TIME ZONE 'Asia/Colombo') / 1800) / 2""",
    "ot_only_when_present": """
        SELECT employee_id FROM ot_records JOIN attendance USING (employee_id, work_date)
        WHERE status <> 'present'""",
    "ot_at_most_60_hours": PAY + "SELECT employee_id FROM ot WHERE hours > 60",
    "overtime_line_matches_ot_records": PAY
    + """SELECT employee_id FROM pay LEFT JOIN ot USING (employee_id, month)
        WHERE pay.overtime <> coalesce(ot.amount, 0)""",
    "hourly_rate_is_basic_by_200": PAY
    + """SELECT o.employee_id FROM ot_records o
        JOIN (SELECT employee_id, min(basic) AS low, max(basic) AS high FROM pay GROUP BY 1) b
        USING (employee_id) WHERE o.hourly_rate * 200 <> low OR low <> high""",
    "earnings_are_gross": PAY + "SELECT employee_id FROM pay WHERE earnings <> gross",
    "deductions_are_gross_minus_net": PAY
    + "SELECT employee_id FROM pay WHERE deductions <> gross - net",
    "advance_at_most_30_percent": PAY + "SELECT employee_id FROM pay WHERE advance > basic * 0.3",
    "ledger_matches_payslip": PAY
    + """SELECT pay.employee_id FROM pay
        LEFT JOIN epf_etf_ledger e USING (employee_id, payroll_run_id)
        WHERE (e.epf_wages, e.epf_employee) IS DISTINCT FROM (pay.basic, pay.epf)""",
    "leave_taken_matches_attendance": """
        SELECT employee_id FROM leave_balances b FULL JOIN (
            SELECT employee_id, extract(year FROM work_date)::int AS year, leave_type,
                count(*) AS days
            FROM attendance WHERE status = 'leave' GROUP BY 1, 2, 3
        ) a USING (employee_id, year, leave_type)
        WHERE b.taken_days IS DISTINCT FROM coalesce(a.days, 0)""",
    "opening_balances_start_at_first_month": """
        SELECT e.employee_id FROM employees e
        LEFT JOIN epf_opening_balances f USING (employee_id)
        LEFT JOIN etf_opening_balances t USING (employee_id)
        CROSS JOIN (SELECT min(month) AS month FROM payroll_runs) first
        WHERE (f.as_of, t.as_of) IS DISTINCT FROM (first.month, first.month)""",
    # Without this, empty tables would pass.
    "everyone_has_all_data": """
        SELECT employee_id FROM employees e
        WHERE (SELECT count(*) FROM payslips p WHERE p.employee_id = e.employee_id) <> 6
        OR (SELECT count(*) FROM leave_balances b WHERE b.employee_id = e.employee_id)
            <> 3 * (SELECT count(DISTINCT year) FROM leave_balances)
        OR (SELECT count(DISTINCT date_trunc('month', work_date)) FROM attendance a
            WHERE a.employee_id = e.employee_id) < 6""",
}

# For every check: one wrong change (that the database itself accepts) and the check must notice it.
MISTAKES = {
    "attendance_matches_roster": "DELETE FROM shift_roster"
    " WHERE employee_id = 'EMP0001' AND work_date = (SELECT min(work_date) FROM shift_roster)",
    "ot_matches_check_out": "UPDATE attendance SET check_out = check_out + interval '1 hour'"
    " WHERE employee_id = 'EMP0002' AND status = 'present'",
    "ot_only_when_present": "UPDATE attendance SET status = 'absent', check_in = NULL,"
    " check_out = NULL WHERE employee_id = 'EMP0003' AND status = 'present'",
    "ot_at_most_60_hours": "UPDATE ot_records SET hours = 24,"
    " amount = round(24 * hourly_rate * 1.5, 2) WHERE employee_id = 'EMP0004'",
    "overtime_line_matches_ot_records": "DELETE FROM ot_records WHERE employee_id = 'EMP0005'",
    "hourly_rate_is_basic_by_200": "UPDATE ot_records SET hourly_rate = 1,"
    " amount = round(hours * 1.5, 2) WHERE employee_id = 'EMP0006'",
    "earnings_are_gross": "UPDATE payslips SET gross = gross + 0.01, net = net + 0.01"
    " WHERE employee_id = 'EMP0007'",
    "deductions_are_gross_minus_net": "UPDATE payslips SET net = net - 0.01,"
    " total_deductions = total_deductions + 0.01 WHERE employee_id = 'EMP0008'",
    "advance_at_most_30_percent": "UPDATE payslip_lines SET amount = 50000 WHERE code = 'advance'",
    "ledger_matches_payslip": "DELETE FROM epf_etf_ledger WHERE employee_id = 'EMP0009'",
    "leave_taken_matches_attendance": "UPDATE attendance SET status = 'absent', leave_type = NULL"
    " WHERE employee_id = 'EMP0010' AND status = 'leave'",
    "opening_balances_start_at_first_month": "DELETE FROM etf_opening_balances"
    " WHERE employee_id = 'EMP0011'",
    "everyone_has_all_data": "DELETE FROM leave_balances WHERE employee_id = 'EMP0012'",
}


def broken(db: Settings, check: str, as_of: date) -> list[str]:
    """The employees that break this rule."""
    values = {"as_of": as_of} if ":as_of" in CHECKS[check] else {}
    return [employee for (employee,) in run_sql(db, CHECKS[check], **values)]


# A normal day, and New Year's Day: two leave years and no attendance yet in the current month.
@pytest.mark.parametrize("as_of", [AS_OF, date(2027, 1, 1)], ids=str)
def test_P2_I1_generated_data_reconciles_for_every_employee(db: Settings, as_of: date) -> None:
    counts = asyncio.run(generate(db, as_of))

    assert counts["employees"] == 2000
    per_section = run_sql(db, "SELECT count(*) FROM employees GROUP BY section_id")
    assert per_section == [(200,)] * 10
    assert {name: broken(db, name, as_of)[:3] for name in CHECKS} == dict.fromkeys(CHECKS, [])

    # The checks must also be able to fail.
    assert MISTAKES.keys() == CHECKS.keys()
    for name, mistake in MISTAKES.items():
        before = len(broken(db, name, as_of))
        run_sql(db, mistake)
        assert len(broken(db, name, as_of)) > before, f"{name} did not notice the mistake"


def test_T2_3_same_seed_and_as_of_give_the_same_data() -> None:
    people = [1, 51, 2000]
    data = make_rows(people, AS_OF, seed=1)

    assert make_rows(people, AS_OF, seed=1) == data
    assert make_rows(people, AS_OF, seed=2) != data
    assert make_rows(people, AS_OF + timedelta(days=1), seed=1) != data


def test_T2_3_dates_fit_every_as_of_day() -> None:
    """Every day from 1 Dec 2026 for 14 months, so also New Year and the end of February."""
    for as_of in (date(2026, 12, 1) + timedelta(days=n) for n in range(425)):
        rows = make_rows([1], as_of)
        worked = {day for _, day, *_ in rows["attendance"]}
        planned = {day for _, day, _ in rows["shift_roster"]}
        months = [month for _, month, _ in rows["payroll_runs"]]
        this_month = as_of.replace(day=1)

        # Six months in a row, and the last one is the month before this one.
        next_months = [(month + timedelta(days=31)).replace(day=1) for month in months]
        assert next_months == [*months[1:], this_month], as_of
        assert len(months) == len(rows["payslips"]) == 6
        for _, _, published_at in rows["payroll_runs"]:
            assert published_at.astimezone(SRI_LANKA).date() <= as_of

        # Every day except Sundays: attendance until yesterday, roster for the next 2 weeks.
        length = (as_of - months[0]).days + 15
        days = {months[0] + timedelta(days=n) for n in range(length)}
        assert planned == {day for day in days if day.weekday() != 6}, as_of
        assert worked == {day for day in planned if day < as_of}, as_of
        assert as_of.year in {year for _, year, *_ in rows["leave_balances"]}


def test_T2_3_first_payslip_month_on_known_days() -> None:
    def months(as_of: date) -> list[str]:
        return [f"{month:%Y-%m}" for _, month, _ in make_rows([1], as_of)["payroll_runs"]]

    assert months(AS_OF) == ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
    assert months(date(2027, 1, 5))[0::5] == ["2026-07", "2026-12"]


def test_T2_3_old_employees_and_accounts_survive(db: Settings) -> None:
    asyncio.run(seed(db))
    run_sql(
        db,
        "INSERT INTO users (employee_id, phone_number, pin_hash)"
        " VALUES ('EMP0001', '+94000000001', 'fake hash')",
    )
    run_sql(db, "UPDATE employees SET phone_number = NULL WHERE employee_id = 'EMP0002'")
    old = "SELECT * FROM employees WHERE employee_id <= 'EMP0050' ORDER BY employee_id"
    employees, users = run_sql(db, old), run_sql(db, "SELECT * FROM users")

    first = asyncio.run(generate(db, AS_OF))
    payslips = run_sql(db, "SELECT * FROM payslips ORDER BY id")
    assert asyncio.run(generate(db, AS_OF)) == first  # the second run replaces, it does not add

    assert len(employees) == 50
    assert run_sql(db, old) == employees
    assert run_sql(db, "SELECT * FROM users") == users
    assert run_sql(db, "SELECT * FROM payslips ORDER BY id") == payslips
    people = run_sql(db, "SELECT full_name, phone_number FROM employees WHERE phone_number <> ''")
    assert len(people) == 1999
    for name, phone in people:
        assert re.fullmatch(r"Test Employee \d{3,4}", name)
        assert re.fullmatch(r"\+9400000\d{4}", phone)


def test_T2_3_generate_refuses_production() -> None:
    with pytest.raises(ValueError, match="only for APP_ENV"):
        asyncio.run(generate(Settings(_env_file=None, app_env="production"), AS_OF))
