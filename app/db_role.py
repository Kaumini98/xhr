"""Gives the database role xhr_app its password (T2.6). `make migrate` runs this.

Migration 0008 creates the role without a password, because migrations are in git. The password
comes from DATABASE_URL in .env. To change it: edit .env, then run `make migrate` again.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.core.db import create_engine

APP_ROLE = "xhr_app"


async def set_password(settings: Settings) -> None:
    """Let xhr_app log in with the password from DATABASE_URL."""
    url = make_url(settings.database_url.get_secret_value())
    if url.username != APP_ROLE or not url.password:
        raise SystemExit(f"DATABASE_URL must have the user {APP_ROLE} and a password")
    engine = create_engine(settings, owner=True)
    try:
        async with engine.begin() as conn:
            # ALTER ROLE takes no parameters, so PostgreSQL itself puts the quotes around it (%L).
            command = await conn.scalar(
                text("SELECT format('ALTER ROLE xhr_app LOGIN PASSWORD %L', CAST(:pw AS text))"),
                {"pw": url.password},
            )
            await conn.exec_driver_sql(str(command))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(set_password(get_settings()))
    print(f"Done: {APP_ROLE} can log in.")
