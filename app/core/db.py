"""Connects to PostgreSQL."""

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import Settings


def create_engine(settings: Settings, *, owner: bool = False) -> AsyncEngine:
    """Build the database engine (it opens connections when needed).

    The API logs in as xhr_app. `owner=True` is only for migrations and fake data: the owner
    ignores row-level security (decision 0011).

    The caller closes it with `await engine.dispose()`.
    """
    secret = settings.owner_database_url if owner else settings.database_url
    if secret is None:
        raise ValueError("OWNER_DATABASE_URL is not set, see .env.example")
    # The address starts with "postgresql://"; SQLAlchemy also needs the driver's name.
    url = make_url(secret.get_secret_value()).set(drivername="postgresql+asyncpg")
    # hide_parameters keeps the values we send (names, phone numbers) out of error messages.
    # PostgreSQL's own text can still contain them, so log only the type of a database error.
    # pool_pre_ping replaces a connection that died, e.g. after PostgreSQL restarted.
    # UTC for every connection, whatever time zone the server or this computer has.
    return create_async_engine(
        url,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"server_settings": {"timezone": "UTC"}},
    )
