"""P2-U1 and P2-U2: the HR tools, tested with a small fake HR system in memory (T2.5)."""

import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from random import Random
from typing import Any

import pytest

from app.adapters.hr.interface import AttendanceDay, LeaveBalance, OTSummary, Payslip, PayslipLine
from app.tools.hr import (
    OTHER_REASON,
    REASONS,
    DataMismatch,
    InvalidMonth,
    NotAvailable,
    explain_deductions,
    get_leave_balance,
    get_ot_summary,
    get_payslip,
)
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


class FakeHR:
    """Has only the questions these tools ask. `asked` remembers each one."""

    def __init__(self, *payslips: Payslip) -> None:
        self.payslips = {payslip.month: payslip for payslip in payslips}
        self.worked = [date(2026, 10, 31), date(2026, 11, 30)]
        self.asked: list[tuple[str, Any]] = []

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
        days = [day for day in self.worked if first_day <= day <= last_day]
        return [AttendanceDay(day, "absent", None, None, None) for day in days]


def use(tool: Callable[..., Any], hr: FakeHR, *month: str, now: datetime = NOW) -> Any:
    """Run one tool for the fake worker, as if it is `now`."""
    return asyncio.run(tool(hr, lambda: now, WORKER, *month))


ALL_TOOLS = pytest.mark.parametrize(
    "tool",
    [get_payslip, explain_deductions, get_leave_balance, get_ot_summary],
    ids=lambda tool: tool.__name__,
)


# --- P2-U1: normal case, no data, invalid month ------------------------------


def test_P2_U1_get_payslip_normal() -> None:
    hr = FakeHR(PAYSLIP)
    assert use(get_payslip, hr, "2026-11") == PAYSLIP
    assert hr.asked == [(WORKER, NOVEMBER)]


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


@ALL_TOOLS
@pytest.mark.parametrize("month", ["2025-11", "2027-01"])  # long ago, and in the future
def test_P2_U1_no_data_is_not_available_yet(tool: Callable[..., Any], month: str) -> None:
    with pytest.raises(NotAvailable, match="^not available yet$"):
        use(tool, FakeHR(PAYSLIP), month)


@ALL_TOOLS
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


@ALL_TOOLS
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
        expected = month.year if tool is get_leave_balance else month
        assert hr.asked[0] == (WORKER, expected)


def test_P2_U1_payslip_of_this_month_is_not_available_yet() -> None:
    for tool in (get_payslip, explain_deductions):
        with pytest.raises(NotAvailable):
            use(tool, FakeHR(PAYSLIP))


def test_P2_U1_amounts_are_never_printed() -> None:
    answer = use(explain_deductions, FakeHR(PAYSLIP), "2026-11")
    amounts = [answer.gross, answer.net, *(item.amount for item in answer.deductions)]
    assert not [amount for amount in amounts if str(amount) in repr(answer)]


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
