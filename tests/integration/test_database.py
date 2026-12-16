"""T1.2: tables, migration and fake employees.

Uses a real, throwaway PostgreSQL 16 (needs Docker). Your own database is never touched.
"""

import asyncio
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from testcontainers.community.postgres import PostgresContainer

from app.core.config import Settings
from app.core.db import create_engine
from tools.seed_employees import seed

ROOT = Path(__file__).parents[2]
ADD_USER = "INSERT INTO users (employee_id, phone_number) VALUES (:employee_id, :phone)"


@pytest.fixture(scope="module")
def server() -> Iterator[Settings]:
    # Synthetic credentials for a throwaway container.
    with PostgresContainer("postgres:16", username="xhr", password="test-only", dbname="xhr") as pg:
        url = SecretStr(pg.get_connection_url(driver=None))
        yield Settings(_env_file=None, app_env="test", database_url=url)


def alembic_config(settings: Settings) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["settings"] = settings
    return config


@pytest.fixture
def db(server: Settings) -> Iterator[Settings]:
    """An empty database with all tables; the tables are removed after the test."""
    config = alembic_config(server)
    command.upgrade(config, "head")
    yield server
    command.downgrade(config, "base")


def run_sql(settings: Settings, sql: str, **values: Any) -> list[Any]:
    """Run one SQL command, save it, and return its rows (if it gives any)."""

    async def run() -> list[Any]:
        engine = create_engine(settings)
        try:
            async with engine.begin() as conn:
                result = await conn.execute(text(sql), values)
                return [tuple(row) for row in result] if result.returns_rows else []
        finally:
            await engine.dispose()

    return asyncio.run(run())


def table_names(settings: Settings) -> set[str]:
    rows = run_sql(settings, "SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    return {name for (name,) in rows} - {"alembic_version"}


def test_T1_2_migration_goes_up_down_and_up(server: Settings) -> None:
    config = alembic_config(server)
    tables = {"companies", "sections", "employees", "users"}

    command.upgrade(config, "head")
    assert table_names(server) == tables
    command.downgrade(config, "base")
    assert table_names(server) == set()
    command.upgrade(config, "head")
    assert table_names(server) == tables
    command.downgrade(config, "base")


def test_T1_2_migration_matches_python_classes(db: Settings) -> None:
    command.check(alembic_config(db))  # raises an error if they differ


def test_T1_2_seed_adds_50_employees_once(db: Settings) -> None:
    expected = {"companies": 1, "sections": 5, "employees": 50}

    assert asyncio.run(seed(db)) == expected
    assert asyncio.run(seed(db)) == expected  # the second run adds nothing

    assert run_sql(db, "SELECT count(*) FROM users") == [(0,)]
    per_section = run_sql(db, "SELECT count(*) FROM employees GROUP BY section_id")
    assert per_section == [(10,)] * 5


def test_T1_2_seeded_people_are_clearly_fake(db: Settings) -> None:
    asyncio.run(seed(db))

    rows = run_sql(db, "SELECT full_name, phone_number FROM employees")

    assert len({phone for _, phone in rows}) == 50
    for name, phone in rows:
        assert re.fullmatch(r"Test Employee \d{3}", name)
        assert re.fullmatch(r"\+940000000\d{2}", phone)


@pytest.mark.parametrize(
    ("employee_id", "phone", "broken_rule"),
    [
        ("EMP0001", "+94000000002", "uq_users_employee_id"),
        ("EMP0002", "+94000000001", "uq_users_phone_number"),
        ("EMP9999", "+94000000002", "fk_users_employee_id"),
        ("EMP0002", "0000000002", "ck_users_phone_format"),
    ],
)
def test_T1_2_database_refuses_bad_user(
    db: Settings, employee_id: str, phone: str, broken_rule: str
) -> None:
    asyncio.run(seed(db))
    run_sql(db, ADD_USER, employee_id="EMP0001", phone="+94000000001")

    with pytest.raises(IntegrityError, match=broken_rule):
        run_sql(db, ADD_USER, employee_id=employee_id, phone=phone)

    assert run_sql(db, "SELECT employee_id FROM users") == [("EMP0001",)]


def test_T1_2_seed_refuses_production() -> None:
    with pytest.raises(ValueError, match="only for APP_ENV"):
        asyncio.run(seed(Settings(_env_file=None, app_env="production")))
