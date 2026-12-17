"""The HR tools: each function answers one worker question with data from `HRSystem` (T2.5).

Rules for every tool:
- `employee_id` comes from the login session, never from a message or the model (T2.6).
- `month` is text like "2026-11". None means this month in Sri Lanka.
- A tool returns real data or raises a `ToolError`. It never estimates.
- Never log names or amounts.
"""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from app.adapters.hr.interface import HRSystem, LeaveBalance, OTSummary, Payslip
from app.core.clock import Clock, today

# Only the years 2000 to 2099. [0-9] and not \d, which also accepts digits of other scripts.
MONTH = re.compile(r"(20[0-9]{2})-(0[1-9]|1[0-2])")


class ToolError(Exception):
    """A tool cannot answer. The message never contains personal data or what was typed."""


class InvalidMonth(ToolError):
    def __init__(self) -> None:
        super().__init__("The month is not valid. Use YYYY-MM, for example 2026-11")


class NotAvailable(ToolError):
    def __init__(self) -> None:
        super().__init__("not available yet")


class DataMismatch(ToolError):
    def __init__(self) -> None:
        super().__init__("The deductions do not add up to gross minus net")


# Code of the payslip line -> why it is deducted. Rules: decision 0010.
REASONS = {
    "epf_employee": "Your own EPF contribution: 8% of your basic pay",
    "advance": "Repayment of a salary advance",
    "meals": "Meals at work",
    "welfare": "Welfare contribution",
}
OTHER_REASON = "Other deduction"


# repr=False keeps pay amounts out of logs if one of these objects is ever printed.
@dataclass(frozen=True)
class Deduction:
    code: str
    reason: str
    amount: Decimal = field(repr=False)


@dataclass(frozen=True)
class DeductionsExplained:
    """The amounts of all deductions add up exactly to gross - net."""

    month: date  # the first day of the month
    gross: Decimal = field(repr=False)
    net: Decimal = field(repr=False)
    deductions: tuple[Deduction, ...]


def _first_day(month: str | None, clock: Clock) -> date:
    """Turn "2026-11" into 1 November 2026, and None into the first day of this month."""
    if month is None:
        return today(clock).replace(day=1)
    match = MONTH.fullmatch(month)
    if match is None:
        raise InvalidMonth
    return date(int(match[1]), int(match[2]), 1)


async def get_payslip(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> Payslip:
    """The payslip of one month: gross, deductions, net and all lines."""
    payslip = await hr.get_payslip(employee_id, _first_day(month, clock))
    if payslip is None:
        raise NotAvailable
    return payslip


async def explain_deductions(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> DeductionsExplained:
    """Why net is lower than gross: every deduction with its amount and reason."""
    payslip = await get_payslip(hr, clock, employee_id, month)
    deductions = tuple(
        Deduction(line.code, REASONS.get(line.code, OTHER_REASON), line.amount)
        for line in payslip.lines
        if line.line_type == "deduction"
    )
    # No explanation is better than a wrong one about somebody's pay.
    if sum(item.amount for item in deductions) != payslip.gross - payslip.net:
        raise DataMismatch
    return DeductionsExplained(payslip.month, payslip.gross, payslip.net, deductions)


async def get_leave_balance(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> list[LeaveBalance]:
    """The leave balances of the whole year that `month` is in, as they are now."""
    balances = await hr.get_leave_balances(employee_id, _first_day(month, clock).year)
    if not balances:
        raise NotAvailable
    return balances


async def get_ot_summary(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> OTSummary:
    """OT hours and amount of one month. For this month: the total so far."""
    first_day = _first_day(month, clock)
    summary = await hr.get_ot_summary(employee_id, first_day)
    if summary.hours == 0:
        # 0 can mean "no OT" or "no data". Only attendance in that month proves "no OT".
        next_month = (first_day + timedelta(days=31)).replace(day=1)
        last_day = next_month - timedelta(days=1)
        if not await hr.get_attendance(employee_id, first_day, last_day):
            raise NotAvailable
    return summary
