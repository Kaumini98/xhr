"""Answers the HRSystem questions from our own PostgreSQL tables (T2.4).

The tables are in docs/data-model.md, the pay rules in decision 0010. This file only reads.
Every query must filter on employee_id. Never log names or amounts.

Second lock (decision 0011): PostgreSQL itself shows only the rows of the logged-in employee.
"""

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import Executable, Row, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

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
from app.core.models import (
    Attendance,
    Company,
    Employee,
    EpfEtfEntry,
    EpfOpeningBalance,
    EtfOpeningBalance,
    OvertimeRecord,
    PayrollRun,
    RosterEntry,
    Section,
    Shift,
)
from app.core.models import LeaveBalance as LeaveRow
from app.core.models import Payslip as PayslipRow
from app.core.models import PayslipLine as LineRow


class PostgresHRSystem:
    """Fits the `HRSystem` shape. The caller owns the engine and closes it.

    `session_employee_id` is the employee of the login session. Questions about anyone else
    find nothing, whatever the methods below are asked.
    """

    def __init__(self, engine: AsyncEngine, session_employee_id: str) -> None:
        self._engine = engine
        self._session_employee_id = session_employee_id

    async def _rows(self, query: Executable) -> Sequence[Row[*tuple[Any, ...]]]:
        """The only place that talks to the database."""
        async with self._engine.begin() as conn:
            # "true": only for this transaction, so the next user of the connection starts empty.
            who = func.set_config("app.employee_id", self._session_employee_id, True)
            await conn.execute(select(who))
            return (await conn.execute(query)).all()

    async def get_employee(self, employee_id: str) -> EmployeeInfo | None:
        # The employees table has no row-level security (registration looks people up before
        # they log in), so this method checks it itself: only the session's own employee.
        if employee_id != self._session_employee_id:
            return None
        rows = await self._rows(
            select(Employee.employee_id, Employee.full_name, Section.name, Company.name)
            .join(Section, Employee.section_id == Section.id)
            .join(Company, Section.company_id == Company.id)
            .where(Employee.employee_id == employee_id)
        )
        return EmployeeInfo(*rows[0]) if rows else None

    async def get_payslip(self, employee_id: str, month: date) -> Payslip | None:
        # One row for each line; the month and the totals are repeated on every row.
        rows = await self._rows(
            select(
                PayrollRun.month,
                PayslipRow.gross,
                PayslipRow.total_deductions,
                PayslipRow.net,
                LineRow.code,
                LineRow.line_type,
                LineRow.amount,
            )
            .join(PayrollRun, PayslipRow.payroll_run_id == PayrollRun.id)
            # "outer": a payslip without lines must still be found.
            .join(LineRow, LineRow.payslip_id == PayslipRow.id, isouter=True)
            .where(
                PayslipRow.employee_id == employee_id,
                PayrollRun.month == month.replace(day=1),
                PayrollRun.published_at.is_not(None),
            )
            .order_by(LineRow.line_type.desc(), LineRow.code)  # "earning" before "deduction"
        )
        if not rows:
            return None
        first = rows[0]
        lines = tuple(
            PayslipLine(row.code, row.line_type, row.amount) for row in rows if row.code is not None
        )
        return Payslip(first.month, first.gross, first.total_deductions, first.net, lines)

    async def get_leave_balances(self, employee_id: str, year: int) -> list[LeaveBalance]:
        rows = await self._rows(
            select(LeaveRow.leave_type, LeaveRow.entitled_days, LeaveRow.taken_days)
            .where(LeaveRow.employee_id == employee_id, LeaveRow.year == year)
            .order_by(LeaveRow.leave_type)
        )
        return [LeaveBalance(*row) for row in rows]

    async def get_ot_summary(self, employee_id: str, month: date) -> OTSummary:
        first_day = month.replace(day=1)
        next_month = (first_day + timedelta(days=31)).replace(day=1)
        rows = await self._rows(
            select(func.sum(OvertimeRecord.hours), func.sum(OvertimeRecord.amount)).where(
                OvertimeRecord.employee_id == employee_id,
                OvertimeRecord.work_date >= first_day,
                OvertimeRecord.work_date < next_month,
            )
        )
        hours, amount = rows[0]  # a sum always gives one row; it is empty if there was no OT
        return OTSummary(first_day, hours or Decimal(0), amount or Decimal(0))

    async def get_attendance(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[AttendanceDay]:
        rows = await self._rows(
            select(
                Attendance.work_date,
                Attendance.status,
                Attendance.leave_type,
                Attendance.check_in,
                Attendance.check_out,
            )
            .where(
                Attendance.employee_id == employee_id,
                Attendance.work_date.between(first_day, last_day),
            )
            .order_by(Attendance.work_date)
        )
        return [AttendanceDay(*row) for row in rows]

    async def get_shift_roster(
        self, employee_id: str, first_day: date, last_day: date
    ) -> list[RosterDay]:
        rows = await self._rows(
            select(RosterEntry.work_date, Shift.name, Shift.starts_at, Shift.ends_at)
            .join(Shift, RosterEntry.shift_id == Shift.id)
            .where(
                RosterEntry.employee_id == employee_id,
                RosterEntry.work_date.between(first_day, last_day),
            )
            .order_by(RosterEntry.work_date)
        )
        return [RosterDay(*row) for row in rows]

    async def get_epf_etf_balance(self, employee_id: str) -> EpfEtfBalance | None:
        opening = await self._rows(
            select(EpfOpeningBalance.amount, EtfOpeningBalance.amount)
            .join(EtfOpeningBalance, EtfOpeningBalance.employee_id == EpfOpeningBalance.employee_id)
            .where(EpfOpeningBalance.employee_id == employee_id)
        )
        if not opening:
            return None
        paid_in = await self._rows(
            select(
                func.sum(EpfEtfEntry.epf_employee + EpfEtfEntry.epf_employer),
                func.sum(EpfEtfEntry.etf_employer),
                func.max(PayrollRun.month),
            )
            .join(PayrollRun, EpfEtfEntry.payroll_run_id == PayrollRun.id)
            .where(EpfEtfEntry.employee_id == employee_id, PayrollRun.published_at.is_not(None))
        )
        epf_before, etf_before = opening[0]
        epf, etf, last_month = paid_in[0]  # empty if no month is published yet
        return EpfEtfBalance(
            epf_before + (epf or Decimal(0)), etf_before + (etf or Decimal(0)), last_month
        )
