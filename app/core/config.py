"""Application settings, read from environment variables (and `.env` if present).

All names are listed in `.env.example`. Never log `database_url` or `redis_url`:
they contain the password.
"""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    log_level: str = "INFO"
    # SecretStr hides the value if the settings object is ever printed or logged.
    database_url: SecretStr = SecretStr("postgresql://xhr:change-me@localhost:5432/xhr")
    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")
    # How long /health waits for each dependency before calling it "down".
    health_timeout_seconds: float = Field(default=2.0, gt=0)
    # The only browser origin (scheme://host:port) allowed to call the API (CORS).
    web_origin: str = "http://localhost:5173"
    # Largest request body accepted, in bytes; bigger requests get HTTP 413.
    max_request_bytes: int = Field(default=65536, gt=0)


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once and then reused."""
    return Settings()
