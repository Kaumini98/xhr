"""T2.4: what every HRSystem adapter must do. The MCP adapter (P7-I1) must pass this unchanged.

Uses only the interface: no SQL and no adapter names here. The data is in conftest.py.
"""

import time as system_time
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

import pytest

from app.adapters.hr.interface import (
    AttendanceDay,
    EmployeeInfo,
    EpfEtfBalance,
    LeaveBalance,
    OTSummary,
    Payslip,
    PayslipLine,
    RosterDay,
)
from app.core.clock import SRI_LANKA, today
from tests.contract.conftest import Ask

AS_OF = date(2026, 12, 17)
TOMORROW = AS_OF + timedelta(days=1)
OCTOBER, NOVEMBER, DECEMBER = date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)

NOVEMBER_PAYSLIP = Payslip(
    month=NOVEMBER,
    gross=Decimal("30808.03"),
    total_deductions=Decimal("4401.60"),
    net=Decimal("26406.43"),
    lines=(
        PayslipLine("basic", "earning", Decimal("30020")),
        PayslipLine("overtime", "earning", Decimal("788.03")),
        PayslipLine("advance", "deduction", Decimal("2000")),
        PayslipLine("epf_employee", "deduction", Decimal("2401.60")),
    ),
)


def test_T2_4_payslip_has_totals_and_lines_in_order(ask: Ask) -> None:
    assert ask(lambda hr: hr.get_payslip("EMP0001", NOVEMBER)) == NOVEMBER_PAYSLIP
    # Any day of the month means that month.
    assert ask(lambda hr: hr.get_payslip("EMP0001", date(2026, 11, 30))) == NOVEMBER_PAYSLIP


def test_T2_4_payslip_is_none_if_not_published_or_missing(ask: Ask) -> None:
    assert ask(lambda hr: hr.get_payslip("EMP0001", AS_OF)) is None  # exists, not published
    assert ask(lambda hr: hr.get_payslip("EMP0001", date(2026, 9, 1))) is None


def test_T2_4_leave_balances(ask: Ask) -> None:
    balances = ask(lambda hr: hr.get_leave_balances("EMP0001", AS_OF.year))

    assert balances == [
        LeaveBalance("annual", 14, 14),
        LeaveBalance("casual", 7, 0),
        LeaveBalance("sick", 7, 1),
    ]
    assert [balance.days_left for balance in balances] == [0, 7, 6]
    assert ask(lambda hr: hr.get_leave_balances("EMP0001", 2025)) == []


def test_T2_4_ot_summary_counts_one_whole_month(ask: Ask) -> None:
    def summary(month: date) -> OTSummary:
        return ask(lambda hr: hr.get_ot_summary("EMP0001", month))

    # OT on 31 October is not in November, and OT on 30 November is.
    assert summary(OCTOBER) == OTSummary(OCTOBER, Decimal("4"), Decimal("900.60"))
    november = OTSummary(NOVEMBER, Decimal("3.5"), Decimal("788.03"))
    assert summary(NOVEMBER) == november
    assert summary(date(2026, 11, 30)) == november
    assert summary(AS_OF) == OTSummary(DECEMBER, Decimal(0), Decimal(0))


def test_T2_4_attendance_includes_first_and_last_day(ask: Ask) -> None:
    def at(day: int, hour: int, minute: int) -> datetime:
        return datetime(2026, 12, day, hour, minute, tzinfo=SRI_LANKA)

    monday = date(2026, 12, 14)
    days = ask(lambda hr: hr.get_attendance("EMP0001", monday, AS_OF))

    assert days == [
        AttendanceDay(monday, "absent", None, None, None),
        AttendanceDay(date(2026, 12, 15), "leave", "sick", None, None),
        AttendanceDay(date(2026, 12, 16), "present", None, at(16, 5, 55), at(16, 14, 5)),
        AttendanceDay(AS_OF, "present", None, at(17, 5, 58), None),  # still at work
    ]
    assert ask(lambda hr: hr.get_attendance("EMP0001", monday, monday)) == days[:1]
    assert ask(lambda hr: hr.get_attendance("EMP0001", TOMORROW, TOMORROW)) == []


def test_T2_4_shift_roster_shows_the_plan(ask: Ask) -> None:
    night = ("Night", time(22), time(6))  # ends the next morning

    tomorrow = ask(lambda hr: hr.get_shift_roster("EMP0001", TOMORROW, TOMORROW))
    assert tomorrow == [RosterDay(TOMORROW, *night)]

    # Sunday the 20th has no shift, so it is not in the list.
    assert ask(lambda hr: hr.get_shift_roster("EMP0001", TOMORROW, date(2026, 12, 21))) == [
        RosterDay(TOMORROW, *night),
        RosterDay(date(2026, 12, 19), *night),
        RosterDay(date(2026, 12, 21), "Morning", time(6), time(14)),
    ]


@pytest.fixture(params=["UTC", "Asia/Colombo", "America/New_York"])
def computer_time_zone(request: pytest.FixtureRequest) -> Iterator[None]:
    """Pretend this computer is in another time zone: the answers must not change."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TZ", request.param)
        system_time.tzset()
        yield
    system_time.tzset()


def test_T2_4_night_shift_over_midnight_at_month_end(computer_time_zone: None, ask: Ask) -> None:
    # 02:00 on 1 December in Sri Lanka, in the middle of the shift. In UTC it is still November.
    now = datetime(2026, 11, 30, 20, 30, tzinfo=UTC)
    day = today(lambda: now)
    yesterday, tomorrow = day - timedelta(days=1), day + timedelta(days=1)
    assert (yesterday, day, tomorrow) == (date(2026, 11, 30), DECEMBER, date(2026, 12, 2))

    # The whole shift belongs to the day it started: 30 November.
    check_in = datetime(2026, 11, 30, 21, 55, tzinfo=SRI_LANKA)
    check_out = datetime(2026, 12, 1, 7, 5, tzinfo=SRI_LANKA)
    assert ask(lambda hr: hr.get_attendance("EMP0003", yesterday, tomorrow), "EMP0003") == [
        AttendanceDay(yesterday, "present", None, check_in, check_out)
    ]
    assert ask(lambda hr: hr.get_shift_roster("EMP0003", yesterday, tomorrow), "EMP0003") == [
        RosterDay(yesterday, "Night", time(22), time(6)),
        RosterDay(tomorrow, "Morning", time(6), time(14)),
    ]

    # So its OT is in November, although the extra hour was worked on 1 December.
    def ot(month: date) -> OTSummary:
        return ask(lambda hr: hr.get_ot_summary("EMP0003", month), "EMP0003")

    assert ot(yesterday) == OTSummary(NOVEMBER, Decimal(1), Decimal(300))
    assert ot(day) == OTSummary(DECEMBER, Decimal(0), Decimal(0))


def test_T2_4_epf_etf_balance_is_opening_plus_published_months(ask: Ask) -> None:
    # EPF 100,000 + 2 x (2,401.60 + 3,602.40). ETF 15,000 + 2 x 900.60. December is not published.
    assert ask(lambda hr: hr.get_epf_etf_balance("EMP0001")) == EpfEtfBalance(
        epf=Decimal("112008.00"), etf=Decimal("16801.20"), last_month=NOVEMBER
    )
    # A new employee without any payroll month.
    new = ask(lambda hr: hr.get_epf_etf_balance("EMP0003"), "EMP0003")
    assert new == EpfEtfBalance(Decimal(0), Decimal(0), None)


def test_T2_4_another_employee_gets_only_their_own_data(ask: Ask) -> None:
    year_start, year_end = date(2026, 1, 1), date(2026, 12, 31)

    payslip = ask(lambda hr: hr.get_payslip("EMP0002", NOVEMBER), "EMP0002")
    assert (payslip.gross, payslip.net, len(payslip.lines)) == (41200, 38000, 3)
    assert (
        ask(lambda hr: hr.get_payslip("EMP0002", OCTOBER), "EMP0002") is None
    )  # only EMP0001 has one
    leave = ask(lambda hr: hr.get_leave_balances("EMP0002", 2026), "EMP0002")
    assert leave == [LeaveBalance("annual", 14, 3)]
    ot = ask(lambda hr: hr.get_ot_summary("EMP0002", NOVEMBER), "EMP0002")
    assert (ot.hours, ot.amount) == (4, 1200)  # without the OT of 1 December
    attendance = ask(lambda hr: hr.get_attendance("EMP0002", year_start, year_end), "EMP0002")
    worked = [date(2026, 11, 2), date(2026, 12, 1), date(2026, 12, 15)]
    assert [day.work_date for day in attendance] == worked
    roster = ask(lambda hr: hr.get_shift_roster("EMP0002", year_start, year_end), "EMP0002")
    assert roster == [RosterDay(TOMORROW, "Morning", time(6), time(14))]
    balance = ask(lambda hr: hr.get_epf_etf_balance("EMP0002"), "EMP0002")
    assert (balance.epf, balance.etf) == (58000, 8200)


def test_T2_4_unknown_employee_gets_nothing(ask: Ask) -> None:
    nobody = "EMP9999"

    assert ask(lambda hr: hr.get_payslip(nobody, NOVEMBER), nobody) is None
    assert ask(lambda hr: hr.get_leave_balances(nobody, 2026), nobody) == []
    assert ask(lambda hr: hr.get_ot_summary(nobody, NOVEMBER), nobody).hours == 0
    assert ask(lambda hr: hr.get_attendance(nobody, NOVEMBER, AS_OF), nobody) == []
    assert ask(lambda hr: hr.get_shift_roster(nobody, AS_OF, TOMORROW), nobody) == []
    assert ask(lambda hr: hr.get_epf_etf_balance(nobody), nobody) is None


def test_T2_4_amounts_are_exact_and_never_printed(ask: Ask) -> None:
    payslip = ask(lambda hr: hr.get_payslip("EMP0001", NOVEMBER))
    ot = ask(lambda hr: hr.get_ot_summary("EMP0001", NOVEMBER))
    balance = ask(lambda hr: hr.get_epf_etf_balance("EMP0001"))

    amounts = [payslip.gross, payslip.total_deductions, payslip.net, ot.amount]
    amounts += [balance.epf, balance.etf, *(line.amount for line in payslip.lines)]
    assert {type(number) for number in [*amounts, ot.hours]} == {Decimal}
    printed = repr([payslip, ot, balance])
    assert not [amount for amount in amounts if str(amount) in printed]


def test_T2_6_logged_in_employee_cannot_ask_about_another(ask: Ask) -> None:
    """EMP0001 is logged in, but a mistake in our code asks for EMP0002."""
    other = "EMP0002"

    assert ask(lambda hr: hr.get_payslip(other, NOVEMBER)) is None
    assert ask(lambda hr: hr.get_leave_balances(other, 2026)) == []
    assert ask(lambda hr: hr.get_ot_summary(other, NOVEMBER)).hours == 0
    assert ask(lambda hr: hr.get_attendance(other, NOVEMBER, AS_OF)) == []
    assert ask(lambda hr: hr.get_shift_roster(other, AS_OF, TOMORROW)) == []
    assert ask(lambda hr: hr.get_epf_etf_balance(other)) is None


def test_T2_8_get_employee_returns_name_section_company(ask: Ask) -> None:
    employee = ask(lambda hr: hr.get_employee("EMP0001"))

    assert employee == EmployeeInfo(
        "EMP0001", "Test Employee 001", "Cutting", "ABC Company (Pvt) Ltd"
    )
    assert "Test Employee" not in repr(employee)  # the name never reaches a log


def test_T2_8_get_employee_of_another_worker_or_nobody_is_none(ask: Ask) -> None:
    # The employees table has no row-level security, so the adapter itself must refuse this.
    assert ask(lambda hr: hr.get_employee("EMP0002")) is None  # EMP0001 is logged in
    assert ask(lambda hr: hr.get_employee("EMP9999"), "EMP9999") is None
