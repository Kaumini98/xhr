"""Add 50 fake employees to the development database. Run with: make seed

Everything is made up. The phone numbers cannot be real: no Sri Lankan number has a 0
straight after +94. Safe to run twice: rows that already exist are skipped.
"""

import asyncio

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.config import Settings, get_settings
from app.core.db import create_engine
from app.core.models import Company, Employee, Section

# The same name as in app/prompts/. The people stay clearly fake: "Test Employee 001".
COMPANY = "ABC Company (Pvt) Ltd"
SECTIONS = ["Cutting", "Sewing", "Finishing", "Quality", "Packing"]
EMPLOYEES_PER_SECTION = 10


# Employee number -> section: 1-10 are in Cutting, 11-20 in Sewing, and so on.
SEED_PEOPLE = {
    number: SECTIONS[(number - 1) // EMPLOYEES_PER_SECTION]
    for number in range(1, len(SECTIONS) * EMPLOYEES_PER_SECTION + 1)
}


def employee_id(number: int) -> str:
    """1 -> "EMP0001"."""
    return f"EMP{number:04d}"


async def add_people(conn: AsyncConnection, people: dict[int, str]) -> None:
    """Add the company, the sections and the employees; skip what already exists."""
    await conn.execute(insert(Company).values(name=COMPANY).on_conflict_do_nothing())
    company_id = await conn.scalar(select(Company.id).where(Company.name == COMPANY))

    names = dict.fromkeys(people.values())  # every section once, in order
    sections = [{"company_id": company_id, "name": name} for name in names]
    await conn.execute(insert(Section).values(sections).on_conflict_do_nothing())
    found = await conn.execute(
        select(Section.name, Section.id).where(Section.company_id == company_id)
    )
    section_ids = {name: section_id for name, section_id in found}

    employees = [
        {
            "employee_id": employee_id(number),
            "full_name": f"Test Employee {number:03d}",
            "section_id": section_ids[section],
            "phone_number": f"+94{number:09d}",
        }
        for number, section in people.items()
    ]
    await conn.execute(insert(Employee).values(employees).on_conflict_do_nothing())


async def seed(settings: Settings) -> dict[str, int]:
    """Add the fake rows and return how many rows each table has now."""
    if settings.app_env not in {"local", "test"}:
        raise ValueError("Fake data is only for APP_ENV=local or test")
    engine = create_engine(settings, owner=True)
    try:
        async with engine.begin() as conn:  # all rows are saved together, or none
            await add_people(conn, SEED_PEOPLE)
            return {
                table.__tablename__: await conn.scalar(select(func.count()).select_from(table)) or 0
                for table in (Company, Section, Employee)
            }
    finally:
        await engine.dispose()


if __name__ == "__main__":
    print("Rows now:", asyncio.run(seed(get_settings())))
