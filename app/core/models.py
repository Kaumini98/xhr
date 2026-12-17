"""The database tables, described as Python classes.

    companies -> sections -> employees -> users
    employees -> shift_roster, attendance, leave_balances, payslips
    attendance -> ot_records
    payslips -> payslip_lines, epf_etf_ledger
    employees -> epf_opening_balances, etf_opening_balances

docs/data-model.md has the full diagram.
`employees` is the HR record. `users` holds XHR accounts: at most one per employee.
`audit_log` stands alone: what happened to the accounts.
After changing a class here, add a migration in migrations/versions/ as well.
Never log an employee's name, phone number or pay amounts.
"""

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    MetaData,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# One way to store a phone number: +94 and 9 digits, e.g. +94000000001.
PHONE_RULE = r"phone_number ~ '^\+94[0-9]{9}$'"


# The same four as LANGUAGES in app/core/language.py.
LANGUAGE_RULE = "preferred_language IN ('sinhala', 'tamil', 'english', 'singlish')"


LEAVE_TYPE_RULE = "leave_type IN ('annual', 'casual', 'sick')"

# Amounts in LKR: exact numbers with 2 decimals, read as Decimal. Never use float for money.
Money = Numeric(12, 2)


class Base(DeclarativeBase):
    # Gives every rule a predictable name, e.g. "uq_users_phone_number".
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        }
    )


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Section(Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("company_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    name: Mapped[str] = mapped_column(String(100))


class Employee(Base):
    """An HR record. The company is found through the section."""

    __tablename__ = "employees"
    __table_args__ = (CheckConstraint(PHONE_RULE, name="phone_format"),)

    employee_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"), index=True)
    # HR records can have no phone, or one phone shared by two employees.
    phone_number: Mapped[str | None] = mapped_column(String(12))


class User(Base):
    """An XHR account, created by registration (T1.3)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(PHONE_RULE, name="phone_format"),
        CheckConstraint(LANGUAGE_RULE, name="preferred_language_known"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), unique=True)
    phone_number: Mapped[str] = mapped_column(String(12), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Argon2 hash, never the PIN itself. Empty until the worker sets a PIN (T1.4).
    pin_hash: Mapped[str | None] = mapped_column(String(200))
    failed_pin_attempts: Mapped[int] = mapped_column(server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Chosen with the "language" command (T1.5). Empty: follow the language of each message.
    preferred_language: Mapped[str | None] = mapped_column(String(10))


class AuditEntry(Base):
    """One event (T1.8). Add rows only with app/core/audit.py; the database refuses changes."""

    __tablename__ = "audit_log"
    # Only small letters and "_": a phone number, PIN or date does not fit, even by mistake.
    __table_args__ = tuple(
        CheckConstraint(f"{name} ~ '^[a-z_]+$'", name=f"{name}_is_code")
        for name in ("actor", "action", "outcome")
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actor: Mapped[str] = mapped_column(String(30))
    # Empty if the typed ID is not a real employee. Not a foreign key on purpose: audit rows
    # must not stop HR from deleting an employee.
    employee_id: Mapped[str | None] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(30))
    outcome: Mapped[str] = mapped_column(String(30))


# --- Time and leave (T2.2) ---------------------------------------------------


class Shift(Base):
    """A kind of shift. If it ends before it starts, it ends the next morning."""

    __tablename__ = "shifts"
    __table_args__ = (CheckConstraint("starts_at <> ends_at", name="has_length"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    starts_at: Mapped[time]
    ends_at: Mapped[time]


class RosterEntry(Base):
    """The plan: which shift an employee works on a day. No row: no shift is planned."""

    __tablename__ = "shift_roster"

    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    work_date: Mapped[date] = mapped_column(primary_key=True)
    shift_id: Mapped[int] = mapped_column(ForeignKey("shifts.id"), index=True)


class Attendance(Base):
    """What really happened on a day."""

    __tablename__ = "attendance"
    __table_args__ = (
        CheckConstraint("status IN ('present', 'absent', 'leave')", name="status_known"),
        CheckConstraint(LEAVE_TYPE_RULE, name="leave_type_known"),
        CheckConstraint(
            "(status = 'leave') = (leave_type IS NOT NULL)", name="leave_type_only_on_leave"
        ),
        CheckConstraint(
            "(status = 'present') = (check_in IS NOT NULL)", name="check_in_only_if_present"
        ),
        CheckConstraint(
            "check_out IS NULL OR (check_in IS NOT NULL AND check_out > check_in)",
            name="check_out_after_check_in",
        ),
    )

    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    work_date: Mapped[date] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(10))
    leave_type: Mapped[str | None] = mapped_column(String(10))
    check_in: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Empty while the employee is still at work.
    check_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LeaveBalance(Base):
    """One leave type in one year. Days left = entitled_days - taken_days."""

    __tablename__ = "leave_balances"
    __table_args__ = (
        CheckConstraint(LEAVE_TYPE_RULE, name="leave_type_known"),
        CheckConstraint(
            "entitled_days = CASE leave_type WHEN 'annual' THEN 14 ELSE 7 END",
            name="entitled_days_by_type",
        ),
        CheckConstraint("taken_days BETWEEN 0 AND entitled_days", name="taken_days_in_range"),
    )

    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    year: Mapped[int] = mapped_column(primary_key=True)
    leave_type: Mapped[str] = mapped_column(String(10), primary_key=True)
    entitled_days: Mapped[int]
    taken_days: Mapped[int] = mapped_column(server_default="0")


class OvertimeRecord(Base):
    """Overtime (OT) on one day, paid at 1.5 times the hourly rate of that day."""

    __tablename__ = "ot_records"
    __table_args__ = (
        # No OT on a day without an attendance row.
        ForeignKeyConstraint(
            ["employee_id", "work_date"], ["attendance.employee_id", "attendance.work_date"]
        ),
        CheckConstraint("hours > 0 AND hours <= 24", name="hours_in_range"),
        CheckConstraint("hourly_rate > 0", name="hourly_rate_positive"),
        CheckConstraint("amount = round(hours * hourly_rate * 1.5, 2)", name="amount_is_correct"),
    )

    employee_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    work_date: Mapped[date] = mapped_column(primary_key=True)
    hours: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    hourly_rate: Mapped[Decimal] = mapped_column(Money)
    amount: Mapped[Decimal] = mapped_column(Money)


# --- Pay (T2.2) --------------------------------------------------------------


class PayrollRun(Base):
    """The payroll of one month."""

    __tablename__ = "payroll_runs"
    __table_args__ = (CheckConstraint("extract(day FROM month) = 1", name="month_is_first_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # The first day of the month, e.g. 2026-12-01.
    month: Mapped[date] = mapped_column(unique=True)
    # Empty: the payslips are not ready, so workers must not see them yet.
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Payslip(Base):
    """One employee's totals for one month. The details are in payslip_lines."""

    __tablename__ = "payslips"
    __table_args__ = (
        UniqueConstraint("employee_id", "payroll_run_id"),
        CheckConstraint("gross >= 0 AND total_deductions >= 0 AND net >= 0", name="not_negative"),
        CheckConstraint("net = gross - total_deductions", name="net_is_correct"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"))
    payroll_run_id: Mapped[int] = mapped_column(ForeignKey("payroll_runs.id"), index=True)
    gross: Mapped[Decimal] = mapped_column(Money)
    total_deductions: Mapped[Decimal] = mapped_column(Money)
    net: Mapped[Decimal] = mapped_column(Money)


class PayslipLine(Base):
    """One earning or deduction. The amount is always above 0; line_type gives the direction."""

    __tablename__ = "payslip_lines"
    __table_args__ = (
        CheckConstraint(
            "(line_type = 'earning' AND code IN ('basic', 'overtime')) OR (line_type = 'deduction'"
            " AND code IN ('epf_employee', 'advance', 'meals', 'welfare'))",
            name="code_matches_type",
        ),
        CheckConstraint("amount > 0", name="amount_positive"),
    )

    payslip_id: Mapped[int] = mapped_column(ForeignKey("payslips.id"), primary_key=True)
    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    line_type: Mapped[str] = mapped_column(String(10))
    amount: Mapped[Decimal] = mapped_column(Money)


class EpfEtfEntry(Base):
    """EPF and ETF of one employee for one month. Only epf_employee is cut from the pay."""

    __tablename__ = "epf_etf_ledger"
    __table_args__ = (
        # No entry without a payslip for the same employee and month.
        ForeignKeyConstraint(
            ["employee_id", "payroll_run_id"], ["payslips.employee_id", "payslips.payroll_run_id"]
        ),
        CheckConstraint("epf_wages > 0", name="epf_wages_positive"),
        CheckConstraint("epf_employee = round(epf_wages * 0.08, 2)", name="epf_employee_is_8"),
        CheckConstraint("epf_employer = round(epf_wages * 0.12, 2)", name="epf_employer_is_12"),
        CheckConstraint("etf_employer = round(epf_wages * 0.03, 2)", name="etf_employer_is_3"),
    )

    employee_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    payroll_run_id: Mapped[int] = mapped_column(primary_key=True)
    # The basic pay of the month, without OT (decision 0010).
    epf_wages: Mapped[Decimal] = mapped_column(Money)
    epf_employee: Mapped[Decimal] = mapped_column(Money)
    epf_employer: Mapped[Decimal] = mapped_column(Money)
    etf_employer: Mapped[Decimal] = mapped_column(Money)


class EpfOpeningBalance(Base):
    """The EPF an employee had before our first month. Balance now = this + the ledger."""

    __tablename__ = "epf_opening_balances"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_not_negative"),)

    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    as_of: Mapped[date]
    amount: Mapped[Decimal] = mapped_column(Money)


class EtfOpeningBalance(Base):
    """The ETF an employee had before our first month. Balance now = this + the ledger."""

    __tablename__ = "etf_opening_balances"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_not_negative"),)

    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), primary_key=True)
    as_of: Mapped[date]
    amount: Mapped[Decimal] = mapped_column(Money)
