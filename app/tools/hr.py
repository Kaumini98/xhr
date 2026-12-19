"""The HR tools: each function answers one worker question with data from `HRSystem` (T2.5).

Rules for every tool:
- `employee_id` comes from the login session, never from a message or the model. Only `run_tool`
  in access.py may call a tool (T2.6).
- `month` is text like "2026-11". None means this month in Sri Lanka.
- A day is text like "2026-12-18". "today" and "tomorrow" are days in Sri Lanka too.
- A tool returns real data or raises a `ToolError`. It never estimates.
- Never log names or amounts.
"""

import re
from dataclasses import dataclass, field, fields
from datetime import date, timedelta
from decimal import Decimal

from app.adapters.hr.interface import (
    AttendanceDay,
    EmployeeInfo,
    EpfEtfBalance,
    HRSystem,
    LeaveBalance,
    OTSummary,
    Payslip,
    RosterDay,
)
from app.core.clock import Clock, today

# Only the years 2000 to 2099. [0-9] and not \d, which also accepts digits of other scripts.
MONTH = re.compile(r"(20[0-9]{2})-(0[1-9]|1[0-2])")
DAY = re.compile(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}")

ONE_DAY, ONE_WEEK = timedelta(days=1), timedelta(days=7)


class ToolError(Exception):
    """A tool cannot answer. The message never contains personal data or what was typed.

    `facts` are what the model may tell the worker, e.g. {"day": "2026-12-20"}: only dates.
    """

    code: str  # the result in the audit log: small letters and "_" only

    def __init__(self, message: str, facts: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.facts = facts or {}


class InvalidMonth(ToolError):
    code = "invalid_month"

    def __init__(self) -> None:
        super().__init__("The month is not valid. Use YYYY-MM, for example 2026-11")


class InvalidDate(ToolError):
    code = "invalid_date"

    def __init__(self) -> None:
        super().__init__("The date is not valid. Use YYYY-MM-DD, for example 2026-12-18")


class NotAvailable(ToolError):
    code = "not_available"

    def __init__(self, facts: dict[str, str] | None = None) -> None:
        super().__init__("not available yet", facts)


class NoRecordOnDay(NotAvailable):
    """No attendance on a day that has passed, e.g. a Sunday or a day off. Never say "absent"."""

    code = "no_record_day"

    def __init__(self, day: date) -> None:
        super().__init__({"day": day.isoformat()})


class PayslipNotReady(NotAvailable):
    """This month's payslip is not published yet, but last month's is (T2.7c)."""

    code = "payslip_not_ready"

    def __init__(self, month: date, offer_month: date) -> None:
        super().__init__({"month": f"{month:%Y-%m}", "offer_month": f"{offer_month:%Y-%m}"})


class DataMismatch(ToolError):
    code = "data_mismatch"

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


@dataclass(frozen=True)
class PayslipDetails(Payslip):
    """A payslip with what the payslip card shows around it (T2.8d)."""

    first_day: date  # the pay period: the whole month
    last_day: date
    worked_days: int  # attendance days with status "present" in the month; leave is not counted
    employee: EmployeeInfo  # for the card only: to_model_text leaves it out


@dataclass(frozen=True)
class Roster:
    """The plan from first_day to last_day. Every day is in exactly one of the three lists."""

    first_day: date
    last_day: date
    shifts: tuple[RosterDay, ...]
    free_days: tuple[date, ...]  # no shift, and the plan goes on after it
    unknown_days: tuple[date, ...]  # perhaps not planned yet: never call these days free


def _first_day(month: str | None, clock: Clock) -> date:
    """Turn "2026-11" into 1 November 2026, and None into the first day of this month."""
    if month is None:
        return today(clock).replace(day=1)
    match = MONTH.fullmatch(month)
    if match is None:
        raise InvalidMonth
    return date(int(match[1]), int(match[2]), 1)


def _last_day(first_day: date) -> date:
    """The last day of the month that starts on `first_day`."""
    return (first_day + timedelta(days=31)).replace(day=1) - ONE_DAY


def _day(text: str) -> date:
    """Turn "2026-12-18" into a date. A day that does not exist is refused, e.g. 30 February."""
    # The pattern is needed: fromisoformat alone also accepts "20261218" and week numbers.
    if DAY.fullmatch(text) is None:
        raise InvalidDate
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise InvalidDate from None


def _roster_days(when: str | None, clock: Clock) -> tuple[date, date]:
    """The first and the last day that `when` means."""
    now = today(clock)
    if when == "next week":  # the next Monday to Sunday
        monday = now + timedelta(days=7 - now.weekday())
        return monday, monday + timedelta(days=6)
    if when is None or when == "today":
        day = now
    elif when == "tomorrow":
        day = now + ONE_DAY
    else:
        day = _day(when)
    return day, day


async def _published_payslip(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None
) -> Payslip:
    """The payslip of one month, or NotAvailable / PayslipNotReady."""
    first_day = _first_day(month, clock)
    payslip = await hr.get_payslip(employee_id, first_day)
    if payslip is None:
        this_month = today(clock).replace(day=1)
        last_month = (this_month - ONE_DAY).replace(day=1)
        # Offer last month's payslip only if it really exists.
        if first_day == this_month and await hr.get_payslip(employee_id, last_month):
            raise PayslipNotReady(this_month, last_month)
        raise NotAvailable
    return payslip


async def get_payslip(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> PayslipDetails:
    """The payslip of one month: gross, deductions, net and all lines, with the pay period, the
    worked days and who it is for (T2.8d)."""
    payslip = await _published_payslip(hr, clock, employee_id, month)
    employee = await hr.get_employee(employee_id)
    if employee is None:
        raise NotAvailable
    last_day = _last_day(payslip.month)
    days = await hr.get_attendance(employee_id, payslip.month, last_day)
    return PayslipDetails(
        **{item.name: getattr(payslip, item.name) for item in fields(Payslip)},
        first_day=payslip.month,
        last_day=last_day,
        worked_days=sum(1 for day in days if day.status == "present"),
        employee=employee,
    )


async def explain_deductions(
    hr: HRSystem, clock: Clock, employee_id: str, month: str | None = None
) -> DeductionsExplained:
    """Why net is lower than gross: every deduction with its amount and reason."""
    payslip = await _published_payslip(hr, clock, employee_id, month)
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
        if not await hr.get_attendance(employee_id, first_day, _last_day(first_day)):
            raise NotAvailable
    return summary


async def get_attendance(
    hr: HRSystem,
    clock: Clock,
    employee_id: str,
    month: str | None = None,
    day: str | None = None,
) -> list[AttendanceDay]:
    """What really happened in one month, or on one day. If both are given, `day` is used."""
    if day is not None:
        first_day = last_day = _day(day)
    else:
        first_day = _first_day(month, clock)
        last_day = _last_day(first_day)
    days = await hr.get_attendance(employee_id, first_day, last_day)
    if not days:
        if day is not None and first_day <= today(clock):
            raise NoRecordOnDay(first_day)  # a future day has no record *yet*
        raise NotAvailable
    return days


async def get_shift_roster(
    hr: HRSystem, clock: Clock, employee_id: str, when: str | None = None
) -> Roster:
    """The planned shifts. `when`: "today" (or None), "tomorrow", "next week" or a date."""
    first_day, last_day = _roster_days(when, clock)
    # A day without a shift can mean "free" or "not planned yet". Only planned shifts before and
    # after that day prove "free", so a week on both sides is read too.
    nearby = await hr.get_shift_roster(employee_id, first_day - ONE_WEEK, last_day + ONE_WEEK)
    planned = [shift.work_date for shift in nearby]

    free: list[date] = []
    unknown: list[date] = []
    for number in range((last_day - first_day).days + 1):
        day = first_day + timedelta(days=number)
        if day in planned:
            continue
        is_free = any(other < day for other in planned) and any(other > day for other in planned)
        (free if is_free else unknown).append(day)

    shifts = tuple(shift for shift in nearby if first_day <= shift.work_date <= last_day)
    if not shifts and not free:
        raise NotAvailable
    return Roster(first_day, last_day, shifts, tuple(free), tuple(unknown))


async def get_epf_etf_balance(hr: HRSystem, clock: Clock, employee_id: str) -> EpfEtfBalance:
    """Opening balance plus all published months, as it is now (decision 0010).

    It takes no month. `clock` is not used: it is here so that all tools are called the same way.
    """
    balance = await hr.get_epf_etf_balance(employee_id)
    if balance is None:
        raise NotAvailable
    return balance
