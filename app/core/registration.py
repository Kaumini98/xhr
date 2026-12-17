"""Registration rules (T1.3, decision 0005): who may open an XHR account.

Logging rule: only the result code. Never the employee ID, name or phone number.
"""

import logging
import re
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.core.audit import record
from app.core.models import Company, Employee, Section, User

logger = logging.getLogger("app.registration")

EMPLOYEE_ID = re.compile(r"[A-Z0-9._-]{1,20}")
# 0771234567, +94771234567, 94771234567 or 0094771234567. The group is the last 9 digits.
PHONE = re.compile(r"(?:0|\+?94|0094)([0-9]{9})")

# Result code -> HTTP status and the message the worker sees.
REFUSALS = {
    "bad_phone": (422, "Please enter a valid phone number, for example 077 123 4567."),
    "unknown_id": (404, "Employee ID not found. Please check the number or contact HR."),
    "phone_mismatch": (403, "Phone number does not match our records. Contact HR."),
    "id_registered": (
        409,
        "This Employee ID is already registered. Contact HR if this is not you.",
    ),
    "phone_registered": (409, "This phone number is already linked to another account."),
}


class RegistrationRefused(HTTPException):
    """A rule said no. The API turns this into the usual JSON error."""

    def __init__(self, result: str) -> None:
        status, message = REFUSALS[result]
        super().__init__(status_code=status, detail=message)
        self.result = result


@dataclass(frozen=True)
class EmployeeDetails:
    """The only facts shown to someone who is not logged in."""

    name: str
    company: str
    section: str


def clean_employee_id(typed: str) -> str:
    """ " emp0001 " -> "EMP0001". An impossible ID is refused like an unknown one."""
    employee_id = typed.strip().upper()
    if not EMPLOYEE_ID.fullmatch(employee_id):
        raise RegistrationRefused("unknown_id")
    return employee_id


def id_or_blank(typed: str) -> str:
    """The cleaned Employee ID, or "" (which matches nobody) if it is impossible."""
    try:
        return clean_employee_id(typed)
    except RegistrationRefused:
        return ""


def clean_phone(typed: str) -> str:
    """ "077 123 4567" -> "+94771234567", the one way phones are stored."""
    match = PHONE.fullmatch(re.sub(r"[\s()-]", "", typed))
    if match is None:
        raise RegistrationRefused("bad_phone")
    return f"+94{match.group(1)}"


async def _find(conn: AsyncConnection, employee_id: str) -> tuple[EmployeeDetails, str | None]:
    """The employee's details and HR phone number."""
    row = (
        await conn.execute(
            select(Employee.full_name, Company.name, Section.name, Employee.phone_number)
            .join(Section, Employee.section_id == Section.id)
            .join(Company, Section.company_id == Company.id)
            .where(Employee.employee_id == employee_id)
        )
    ).one_or_none()
    if row is None:
        raise RegistrationRefused("unknown_id")
    name, company, section, hr_phone = row
    return EmployeeDetails(name, company, section), hr_phone


async def lookup(engine: AsyncEngine, employee_id: str) -> EmployeeDetails:
    """Name, company and section of one employee."""
    async with engine.connect() as conn:
        details, _ = await _find(conn, clean_employee_id(employee_id))
    return details


async def _register(engine: AsyncEngine, typed_id: str, typed_phone: str) -> EmployeeDetails:
    phone = clean_phone(typed_phone)
    employee_id = clean_employee_id(typed_id)
    async with engine.begin() as conn:  # saved only if we reach the end without an error
        details, hr_phone = await _find(conn, employee_id)
        if phone != hr_phone:
            raise RegistrationRefused("phone_mismatch")

        # The unique rules in the database decide, so two requests at the same moment cannot
        # both win. "Do nothing" instead of an error also keeps the phone number out of
        # PostgreSQL's own log.
        new_id = await conn.scalar(
            insert(User)
            .values(employee_id=employee_id, phone_number=phone)
            .on_conflict_do_nothing()
            .returning(User.id)
        )
        if new_id is None:
            taken = await conn.scalar(select(User.id).where(User.employee_id == employee_id))
            raise RegistrationRefused("phone_registered" if taken is None else "id_registered")
        await record(conn, "register", "ok", employee_id)
    return details


async def register(engine: AsyncEngine, employee_id: str, phone: str) -> EmployeeDetails:
    """Create the account and return the employee's details, or raise RegistrationRefused."""
    try:
        details = await _register(engine, employee_id, phone)
    except RegistrationRefused as refused:
        logger.info("registration result=%s", refused.result)
        # A new transaction, because the refusal has just undone the first one.
        async with engine.begin() as conn:
            await record(conn, "register", refused.result, id_or_blank(employee_id))
        raise
    logger.info("registration result=ok")
    return details
