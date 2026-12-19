"""P2-U1 and P2-U2: the HR tools, tested with a small fake HR system in memory (T2.5)."""

import asyncio
from collections.abc import Callable
from dataclasses import fields, replace
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from random import Random
from typing import Any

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
from app.tools.hr import (
    OTHER_REASON,
    REASONS,
    DataMismatch,
    InvalidDate,
    InvalidMonth,
    NoRecordOnDay,
    NotAvailable,
    PayslipNotReady,
    Roster,
    explain_deductions,
    get_attendance,
    get_epf_etf_balance,
    get_leave_balance,
    get_ot_summary,
    get_payslip,
    get_shift_roster,
)
from app.tools.schemas import to_model_text
from data.generate import make_rows
from tests.conftest import SECRET_TEXT

AS_OF = date(2026, 12, 17)
NOW = datetime(2026, 12, 17, 4, 0, tzinfo=UTC)  # 09:30 on AS_OF in Sri Lanka
OCTOBER, NOVEMBER, DECEMBER = date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)
WORKER = "EMP0001"

PAYSLIP = Payslip(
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
LEAVE = [LeaveBalance("annual", 14, 4), LeaveBalance("casual", 7, 0), LeaveBalance("sick", 7, 1)]
OT = OTSummary(NOVEMBER, Decimal("3.5"), Decimal("788.03"))
EMPLOYEE = EmployeeInfo(WORKER, "Test Employee 001", "Cutting", "ABC Company (Pvt) Ltd")
BALANCE = EpfEtfBalance(Decimal("112008.00"), Decimal("16801.20"), last_month=NOVEMBER)


def december(*days: int) -> tuple[date, ...]:
    return tuple(date(2026, 12, day) for day in days)


def absent(*days: date) -> list[AttendanceDay]:
    return [AttendanceDay(day, "absent", None, None, None) for day in days]


def morning(*days: date) -> tuple[RosterDay, ...]:
    return tuple(RosterDay(day, "Morning", time(6), time(14)) for day in days)


class FakeHR:
    """Has only the questions these tools ask. `asked` remembers each one."""

    def __init__(self, *payslips: Payslip) -> None:
        self.payslips = {payslip.month: payslip for payslip in payslips}
        self.worked = [date(2026, 10, 31), date(2026, 11, 30)]
        self.present: list[date] = []
        self.employee: EmployeeInfo | None = EMPLOYEE
        # Planned until 14 days after AS_OF, Sundays free: like the fake data (decision 0010).
        self.planned = [day for day in december(*range(1, 32)) if day.weekday() != 6]
        self.balance: EpfEtfBalance | None = BALANCE
        self.asked: list[tuple[str, Any]] = []

    async def get_employee(self, employee_id: str) -> EmployeeInfo | None:
        self.asked.append((employee_id, "employee"))
        return self.employee

    async def get_payslip(self, employee_id: str, month: date) -> Payslip | None:
        self.asked.append((employee_id, month))
        return self.payslips.get(month)

    async def get_leave_balances(self, employee_id: str, year: int) -> list[LeaveBalance]:
        self.asked.append((employee_id, year))
        return LEAVE if year == 2026 else []

    async def get_ot_summary(self, employee_id: str, month: date) -> OTSummary:
        self.asked.append((employee_id, month))
        return OT if month == NOVEMBER else OTSummary(month, Decimal(0), Decimal(0))

    async def get_attendance(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[AttendanceDay]:
        self.asked.append((employee_id, (first_day, last_day)))
        days = absent(*(day for day in self.worked if first_day <= day <= last_day))
        days += [AttendanceDay(day, "present", None, None, None) for day in self.present]
        return sorted(
            (d for d in days if first_day <= d.work_date <= last_day), key=lambda d: d.work_date
        )

    async def get_shift_roster(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[RosterDay]:
        self.asked.append((employee_id, (first_day, last_day)))
        return list(morning(*(day for day in self.planned if first_day <= day <= last_day)))

    async def get_epf_etf_balance(self, employee_id: str) -> EpfEtfBalance | None:
        self.asked.append((employee_id, None))
        return self.balance


def use(
    tool: Callable[..., Any], hr: FakeHR, *period: str, now: datetime = NOW, **more: str
) -> Any:
    """Run one tool for the fake worker, as if it is `now`."""
    return asyncio.run(tool(hr, lambda: now, WORKER, *period, **more))


# The other two, get_shift_roster and get_epf_etf_balance, do not take a month.
MONTH_TOOLS = pytest.mark.parametrize(
    "tool",
    [get_payslip, explain_deductions, get_leave_balance, get_ot_summary, get_attendance],
    ids=lambda tool: tool.__name__,
)


# --- P2-U1: normal case, no data, invalid month or date ----------------------


def test_P2_U1_get_payslip_normal() -> None:
    hr = FakeHR(PAYSLIP)
    answer = use(get_payslip, hr, "2026-11")
    assert Payslip(*(getattr(answer, item.name) for item in fields(Payslip))) == PAYSLIP
    november = (NOVEMBER, date(2026, 11, 30))
    assert hr.asked == [(WORKER, NOVEMBER), (WORKER, "employee"), (WORKER, november)]


def test_T2_8_payslip_has_period_worked_days_and_employee() -> None:
    hr = FakeHR(PAYSLIP)
    hr.present = [
        date(2026, 11, 2),
        date(2026, 11, 30),
        date(2026, 12, 1),
    ]  # 1 December: not November
    hr.worked = [date(2026, 11, 3)]  # absent: not a worked day

    answer = use(get_payslip, hr, "2026-11")

    assert (answer.first_day, answer.last_day) == (NOVEMBER, date(2026, 11, 30))
    assert answer.worked_days == 2
    assert answer.employee == EMPLOYEE


def test_T2_8_payslip_without_an_employee_record_is_not_available() -> None:
    hr = FakeHR(PAYSLIP)
    hr.employee = None
    with pytest.raises(NotAvailable):
        use(get_payslip, hr, "2026-11")


def test_T2_8_model_never_sees_who_the_payslip_is_for() -> None:
    text = to_model_text(use(get_payslip, FakeHR(PAYSLIP), "2026-11"), "english")

    assert "Test Employee" not in text and WORKER not in text and "Cutting" not in text
    assert '"worked_days": 0' in text and '"first_day": "1 November 2026"' in text


def test_P2_U1_explain_deductions_normal() -> None:
    answer = use(explain_deductions, FakeHR(PAYSLIP), "2026-11")

    assert (answer.month, answer.gross, answer.net) == (NOVEMBER, PAYSLIP.gross, PAYSLIP.net)
    assert [(item.code, item.reason, item.amount) for item in answer.deductions] == [
        ("advance", REASONS["advance"], Decimal("2000")),
        ("epf_employee", REASONS["epf_employee"], Decimal("2401.60")),
    ]


def test_P2_U1_get_leave_balance_normal() -> None:
    hr = FakeHR()
    assert use(get_leave_balance, hr) == LEAVE
    assert use(get_leave_balance, hr, "2026-03") == LEAVE  # any month means its whole year
    assert hr.asked == [(WORKER, 2026)] * 2


def test_P2_U1_get_ot_summary_normal() -> None:
    assert use(get_ot_summary, FakeHR(), "2026-11") == OT


def test_P2_U1_ot_of_zero_needs_attendance() -> None:
    hr = FakeHR()
    # The only attendance of October is on the 31st, so the last day must be included.
    assert use(get_ot_summary, hr, "2026-10") == OTSummary(OCTOBER, Decimal(0), Decimal(0))
    with pytest.raises(NotAvailable):
        use(get_ot_summary, hr, "2026-09")


@MONTH_TOOLS
@pytest.mark.parametrize("month", ["2025-11", "2027-01"])  # long ago, and in the future
def test_P2_U1_no_data_is_not_available_yet(tool: Callable[..., Any], month: str) -> None:
    with pytest.raises(NotAvailable, match="^not available yet$"):
        use(tool, FakeHR(PAYSLIP), month)


@MONTH_TOOLS
@pytest.mark.parametrize(
    "month",
    ["", "2026-13", "2026-00", "2026-1", "2026-11-01", "2026-11\n", "November", "9999-12"]
    + ["२०२६-११", SECRET_TEXT],
)
def test_P2_U1_invalid_month_is_refused(tool: Callable[..., Any], month: str) -> None:
    hr = FakeHR(PAYSLIP)
    with pytest.raises(InvalidMonth) as error:
        use(tool, hr, month)
    assert hr.asked == []  # refused before any HR data is read
    assert SECRET_TEXT not in str(error.value)


@MONTH_TOOLS
def test_P2_U1_no_month_means_this_month_in_sri_lanka(tool: Callable[..., Any]) -> None:
    # 20:30 UTC on 31 December 2025 is already 1 January 2026 in Sri Lanka.
    for now, month in [
        (NOW, DECEMBER),
        (datetime(2025, 12, 31, 20, 30, tzinfo=UTC), date(2026, 1, 1)),
    ]:
        hr = FakeHR()
        hr.worked = [month]
        hr.payslips = {month: replace(PAYSLIP, month=month)}
        use(tool, hr, now=now)
        expected = {
            get_leave_balance: month.year,
            get_attendance: (month, month.replace(day=31)),
        }.get(tool, month)
        assert hr.asked[0] == (WORKER, expected)


def test_P2_U1_T2_7c_payslip_of_this_month_offers_last_month() -> None:
    for tool in (get_payslip, explain_deductions):
        for month in ((), ("2026-12",)):  # no month, or this month
            with pytest.raises(PayslipNotReady) as error:
                use(tool, FakeHR(PAYSLIP), *month)
            assert error.value.facts == {"month": "2026-12", "offer_month": "2026-11"}
            assert str(error.value) == "not available yet"
        # Without a November payslip there is nothing to offer.
        with pytest.raises(NotAvailable) as plain:
            use(tool, FakeHR())
        assert plain.value.code == "not_available" and plain.value.facts == {}


def test_T2_7c_past_day_without_record_is_no_record_day() -> None:
    hr = FakeHR()
    for day in ("2026-12-13", "2026-12-17"):  # a Sunday, and today
        with pytest.raises(NoRecordOnDay) as error:
            use(get_attendance, hr, day=day)
        assert error.value.facts == {"day": day}
    with pytest.raises(NotAvailable) as future:
        use(get_attendance, hr, day="2026-12-18")  # tomorrow has no record *yet*
    assert future.value.code == "not_available"
    with pytest.raises(NotAvailable) as month:
        use(get_attendance, hr, "2026-09")  # a whole month: not a day without a record
    assert month.value.code == "not_available"


def test_P2_U1_amounts_are_never_printed() -> None:
    answer = use(explain_deductions, FakeHR(PAYSLIP), "2026-11")
    balance = use(get_epf_etf_balance, FakeHR())
    amounts = [answer.gross, answer.net, *(item.amount for item in answer.deductions)]
    amounts += [balance.epf, balance.etf]
    printed = repr([answer, balance])
    assert not [amount for amount in amounts if str(amount) in printed]


def test_P2_U1_get_attendance_of_a_month() -> None:
    hr = FakeHR()
    hr.worked = [date(2026, 10, 31), NOVEMBER, date(2026, 11, 30), DECEMBER]
    assert use(get_attendance, hr, "2026-11") == absent(NOVEMBER, date(2026, 11, 30))


def test_P2_U1_get_attendance_of_one_day() -> None:
    hr = FakeHR()
    hr.worked = list(december(14, 15))
    monday = absent(*december(14))
    assert use(get_attendance, hr, day="2026-12-14") == monday
    assert use(get_attendance, hr, month="2026-11", day="2026-12-14") == monday  # day wins
    with pytest.raises(NotAvailable):
        use(get_attendance, hr, day="2026-12-18")  # tomorrow


@pytest.mark.parametrize(("when", "day"), [("today", 17), ("tomorrow", 18), ("2026-12-22", 22)])
def test_P2_U1_get_shift_roster_of_one_day(when: str, day: int) -> None:
    (expected,) = december(day)
    answer = use(get_shift_roster, FakeHR(), when)
    assert answer == Roster(expected, expected, morning(expected), (), ())


def test_P2_U1_roster_without_a_day_means_today() -> None:
    assert use(get_shift_roster, FakeHR()) == use(get_shift_roster, FakeHR(), "today")


def test_P2_U1_roster_tomorrow_follows_sri_lanka() -> None:
    # 20:30 UTC on the 17th is already the 18th in Sri Lanka, so tomorrow is the 19th.
    now = datetime(2026, 12, 17, 20, 30, tzinfo=UTC)
    assert use(get_shift_roster, FakeHR(), "tomorrow", now=now).shifts == morning(*december(19))


def test_P2_U1_roster_next_week_is_monday_to_sunday() -> None:
    week = Roster(*december(21, 27), morning(*december(*range(21, 27))), december(27), ())
    for day in (14, 17, 20):  # Monday, Thursday and Sunday
        answer = use(get_shift_roster, FakeHR(), "next week", now=NOW.replace(day=day))
        assert answer == week
    later = use(get_shift_roster, FakeHR(), "next week", now=NOW.replace(day=21))
    assert later.first_day == date(2026, 12, 28)


def test_P2_U1_roster_next_week_over_new_year() -> None:
    hr = FakeHR()
    days = [date(2026, 12, 28) + timedelta(days=number) for number in range(8)]
    hr.planned = [day for day in days if day.weekday() != 6]
    answer = use(get_shift_roster, hr, "next week", now=NOW.replace(day=23))
    sunday = date(2027, 1, 3)
    assert answer == Roster(days[0], sunday, morning(*days[:6]), (sunday,), ())


def test_P2_U1_roster_free_day_has_shifts_before_and_after() -> None:
    (sunday,) = december(20)
    answer = use(get_shift_roster, FakeHR(), "tomorrow", now=NOW.replace(day=19))
    assert answer == Roster(sunday, sunday, (), (sunday,), ())


def test_P2_U1_roster_days_not_planned_yet_are_never_free() -> None:
    # The plan ends on Thursday 31 December.
    answer = use(get_shift_roster, FakeHR(), "next week", now=NOW.replace(day=23))
    assert answer.shifts == morning(*december(28, 29, 30, 31))
    assert answer.free_days == ()
    assert answer.unknown_days == tuple(date(2027, 1, day) for day in (1, 2, 3))


@pytest.mark.parametrize("when", ["2027-01-01", "2026-11-30", "2025-06-01"])
def test_P2_U1_roster_without_a_plan_is_not_available_yet(when: str) -> None:
    with pytest.raises(NotAvailable, match="^not available yet$"):
        use(get_shift_roster, FakeHR(), when)


def test_P2_U1_get_epf_etf_balance_normal() -> None:
    hr = FakeHR()
    assert use(get_epf_etf_balance, hr) == BALANCE
    hr.balance = EpfEtfBalance(Decimal(0), Decimal(0), None)  # new: no published month yet
    assert use(get_epf_etf_balance, hr) == hr.balance
    assert hr.asked == [(WORKER, None)] * 2


def test_P2_U1_epf_etf_balance_without_data_is_not_available_yet() -> None:
    hr = FakeHR()
    hr.balance = None
    with pytest.raises(NotAvailable, match="^not available yet$"):
        use(get_epf_etf_balance, hr)


def test_P2_U1_epf_etf_balance_takes_no_month() -> None:
    hr = FakeHR()
    with pytest.raises(TypeError):
        use(get_epf_etf_balance, hr, "2026-11")
    assert hr.asked == []


@pytest.mark.parametrize(("tool", "name"), [(get_attendance, "day"), (get_shift_roster, "when")])
@pytest.mark.parametrize(
    "day",
    ["", "2026-02-30", "2026-13-01", "2026-1-5", "20261218", "2026-W51-5", "2026-12-18\n"]
    + ["2026-12", "9999-12-31", "someday", "२०२६-१२-१८", SECRET_TEXT],
)
def test_P2_U1_invalid_day_is_refused(tool: Callable[..., Any], name: str, day: str) -> None:
    hr = FakeHR()
    with pytest.raises(InvalidDate) as error:
        use(tool, hr, **{name: day})
    assert hr.asked == []  # refused before any HR data is read
    assert SECRET_TEXT not in str(error.value)


# --- P2-U2: the explanation adds up exactly ----------------------------------


def random_payslips(count: int) -> list[Payslip]:
    """Payslips of the fake data generator, chosen at random but the same in every run."""
    rng = Random(2026)
    rows = make_rows(rng.sample(range(1, 2001), 50), AS_OF)  # 50 people x 6 months = 300
    months = {run_id: month for run_id, month, _ in rows["payroll_runs"]}
    lines: dict[int, list[PayslipLine]] = {}
    for payslip_id, code, line_type, amount in rows["payslip_lines"]:
        lines.setdefault(payslip_id, []).append(PayslipLine(code, line_type, amount))
    return [
        Payslip(months[run_id], gross, cut, net, tuple(lines[payslip_id]))
        for payslip_id, _, run_id, gross, cut, net in rng.sample(rows["payslips"], count)
    ]


def test_P2_U2_deductions_of_200_random_payslips_add_up() -> None:
    payslips = random_payslips(200)
    assert len(payslips) == 200

    codes = set()
    for payslip in payslips:
        answer = use(explain_deductions, FakeHR(payslip), f"{payslip.month:%Y-%m}")
        total = sum(item.amount for item in answer.deductions)
        assert total == payslip.gross - payslip.net
        assert OTHER_REASON not in {item.reason for item in answer.deductions}
        codes |= {item.code for item in answer.deductions}
    assert codes == set(REASONS)  # all four kinds of deduction were really tested


def test_P2_U2_wrong_total_is_refused() -> None:
    one_cent_off = replace(PAYSLIP, net=PAYSLIP.net + Decimal("0.01"))
    with pytest.raises(DataMismatch):
        use(explain_deductions, FakeHR(one_cent_off), "2026-11")


def test_P2_U2_unknown_deduction_is_still_shown() -> None:
    loan = PayslipLine("loan", "deduction", Decimal("100"))
    payslip = replace(PAYSLIP, net=PAYSLIP.net - 100, lines=(*PAYSLIP.lines, loan))

    last = use(explain_deductions, FakeHR(payslip), "2026-11").deductions[-1]
    assert (last.code, last.reason, last.amount) == ("loan", OTHER_REASON, Decimal("100"))
