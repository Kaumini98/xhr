"""Alembic runs this file for every migration command (see `make migrate`)."""

import asyncio

from alembic import context
from sqlalchemy import Connection

from app.core.config import get_settings
from app.core.db import create_engine
from app.core.models import Base


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    # Tests pass their own settings, so they never touch your database.
    settings = context.config.attributes.get("settings") or get_settings()
    engine = create_engine(settings, owner=True)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not set up in this project")
asyncio.run(main())
