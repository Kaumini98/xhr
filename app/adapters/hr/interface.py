"""The questions XHR can ask an HR system, and what the answers look like (T2.4).

Tools use only `HRSystem`, never SQL. Behind it is an adapter: PostgreSQL now, MCP in Phase 7.
Every adapter must pass tests/contract/.

Rules for every adapter:
- `employee_id` comes from the login session, never from a message or the model.
- No data, or an unknown employee, gives None, an empty list or 0 hours. Never an estimate.
- A payroll month that is not published yet stays hidden, also in the EPF/ETF balance.
- Money and hours are Decimal, never float. Check-in and check-out have a time zone.
- `work_date` is the day in Sri Lanka on which the shift starts, also if it ends the next morning.
- Adapters never ask "what is today?": the caller gives the dates.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from typing import Protocol


# repr=False keeps pay amounts out of logs if one of these objects is ever printed.
@dataclass(frozen=True)
class PayslipLine:
    """One earning or deduction. The amount is always above 0; line_type gives the direction."""

    code: str  # e.g. "basic" or "advance"
    line_type: str  # "earning" or "deduction"
    amount: Decimal = field(repr=False)


# repr=False keeps the name out of logs (T2.8d). Never send it to the model.
@dataclass(frozen=True)
class EmployeeInfo:
    employee_id: str
    name: str = field(repr=False)
    section: str
    company: str


@dataclass(frozen=True)
class Payslip:
    month: date  # the first day of the month
    gross: Decimal = field(repr=False)
    total_deductions: Decimal = field(repr=False)
    net: Decimal = field(repr=False)
    lines: tuple[PayslipLine, ...]  # earnings first, then deductions, each sorted by code


@dataclass(frozen=True)
class LeaveBalance:
    leave_type: str  # "annual", "casual" or "sick"
    entitled_days: int
    taken_days: int

    @property
    def days_left(self) -> int:
        return self.entitled_days - self.taken_days


@dataclass(frozen=True)
class OTSummary:
    """The overtime (OT) of one month. Both are 0 if there was none."""

    month: date  # the first day of the month
    hours: Decimal
    amount: Decimal = field(repr=False)


@dataclass(frozen=True)
class AttendanceDay:
    work_date: date
    status: str  # "present", "absent" or "leave"
    leave_type: str | None  # only on leave
    check_in: datetime | None  # only if present
    check_out: datetime | None  # None while the employee is still at work


@dataclass(frozen=True)
class RosterDay:
    """A planned shift. If it ends before it starts, it ends the next morning."""

    work_date: date
    shift_name: str
    starts_at: time
    ends_at: time


@dataclass(frozen=True)
class EpfEtfBalance:
    epf: Decimal = field(repr=False)
    etf: Decimal = field(repr=False)
    last_month: date | None  # the newest month in the balance; None: only the opening balance


class HRSystem(Protocol):
    """What the tools need. `month` can be any day in the month that is meant."""

    async def get_employee(self, employee_id: str) -> EmployeeInfo | None:
        """Name, section and company of the employee, for the payslip card (T2.8d)."""
        ...

    async def get_payslip(self, employee_id: str, month: date) -> Payslip | None:
        """The payslip of one month, or None if there is none or it is not published yet."""
        ...

    async def get_leave_balances(self, employee_id: str, year: int) -> list[LeaveBalance]:
        """One balance for each leave type, sorted by type."""
        ...

    async def get_ot_summary(self, employee_id: str, month: date) -> OTSummary:
        """Total OT hours and amount in one month."""
        ...

    async def get_attendance(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[AttendanceDay]:
        """What really happened, in date order. Both days are included."""
        ...

    async def get_shift_roster(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[RosterDay]:
        """The plan, in date order. Both days are included. A missing day has no shift."""
        ...

    async def get_epf_etf_balance(self, employee_id: str) -> EpfEtfBalance | None:
        """Opening balance plus all published months, or None without an opening balance."""
        ...
