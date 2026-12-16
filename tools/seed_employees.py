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


async def _add_rows(conn: AsyncConnection) -> None:
    await conn.execute(insert(Company).values(name=COMPANY).on_conflict_do_nothing())
    company_id = await conn.scalar(select(Company.id).where(Company.name == COMPANY))

    sections = [{"company_id": company_id, "name": name} for name in SECTIONS]
    await conn.execute(insert(Section).values(sections).on_conflict_do_nothing())
    found = await conn.execute(
        select(Section.name, Section.id).where(Section.company_id == company_id)
    )
    section_ids = {name: section_id for name, section_id in found}

    employees = [
        {
            "employee_id": f"EMP{number:04d}",
            "full_name": f"Test Employee {number:03d}",
            "section_id": section_ids[SECTIONS[(number - 1) // EMPLOYEES_PER_SECTION]],
            "phone_number": f"+94{number:09d}",
        }
        for number in range(1, len(SECTIONS) * EMPLOYEES_PER_SECTION + 1)
    ]
    await conn.execute(insert(Employee).values(employees).on_conflict_do_nothing())


async def seed(settings: Settings) -> dict[str, int]:
    """Add the fake rows and return how many rows each table has now."""
    if settings.app_env not in {"local", "test"}:
        raise ValueError("Fake data is only for APP_ENV=local or test")
    engine = create_engine(settings)
    try:
        async with engine.begin() as conn:  # all rows are saved together, or none
            await _add_rows(conn)
            return {
                table.__tablename__: await conn.scalar(select(func.count()).select_from(table)) or 0
                for table in (Company, Section, Employee)
            }
    finally:
        await engine.dispose()


if __name__ == "__main__":
    print("Rows now:", asyncio.run(seed(get_settings())))
