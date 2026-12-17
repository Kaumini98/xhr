"""Application settings, read from environment variables (and `.env` if present).

All names are listed in `.env.example`. Never log `database_url`, `owner_database_url`,
`redis_url` or `llm_api_key`: they contain secrets.
"""

from decimal import Decimal
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # "NAME=" with nothing after it means "not set": use the default below.
        env_ignore_empty=True,
    )

    app_env: str = "local"
    log_level: str = "INFO"
    # SecretStr hides the value if the settings object is ever printed or logged.
    # For the API: the role xhr_app, which sees only the rows of one employee (decision 0011).
    database_url: SecretStr = SecretStr("postgresql://xhr_app:change-me-too@localhost:5432/xhr")
    # For migrations and fake data only: the owner of the tables. The API container has no value.
    owner_database_url: SecretStr | None = None
    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")
    # How long /health waits for each dependency before calling it "down".
    health_timeout_seconds: float = Field(default=2.0, gt=0)
    # The only browser origin (scheme://host:port) allowed to call the API (CORS).
    web_origin: str = "http://localhost:5173"
    # Largest request body accepted, in bytes; bigger requests get HTTP 413.
    max_request_bytes: int = Field(default=65536, gt=0)

    # Rate limits (T1.7). Chat is counted per worker. Lookup, register, PIN and login are
    # counted per IP address, each on its own.
    chat_limit_per_minute: int = Field(default=20, gt=0)
    ip_limit_per_minute: int = Field(default=60, gt=0)

    # Language model (T1.1). Any provider with an OpenAI-compatible API works.
    llm_provider: str = "deepseek"
    llm_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-flash"
    llm_api_key: SecretStr = SecretStr("")
    # Longest wait for one try, and how many extra tries after a temporary failure.
    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)
    # Prices in USD per 1 million tokens. "Cached" = input the provider has seen recently.
    llm_price_input_usd: Decimal = Field(default=Decimal("0.30"), ge=0)
    llm_price_cached_input_usd: Decimal = Field(default=Decimal("0.006"), ge=0)
    llm_price_output_usd: Decimal = Field(default=Decimal("1.20"), ge=0)
    # How many LKR one USD costs. Not set: the cost is logged as "unknown".
    llm_usd_to_lkr: Decimal | None = Field(default=None, gt=0)


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once and then reused."""
    return Settings()
