"""Settings, read from environment variables or a local .env file."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    # hide_input_in_errors keeps a mistyped password out of the error message.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    environment: Environment = Environment.DEVELOPMENT
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: SecretStr
    cors_origins: list[str] = []

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @model_validator(mode="after")
    def check(self) -> Self:
        try:
            url = make_url(self.database_url.get_secret_value())
        except ArgumentError:
            raise ValueError("DATABASE_URL is not a valid database address") from None
        if url.drivername != "postgresql+psycopg":
            raise ValueError("DATABASE_URL must start with postgresql+psycopg://")
        if self.is_production:
            if url.password in (None, "", "change-me"):
                raise ValueError("DATABASE_URL needs a real password in production")
            if any(not origin.startswith("https://") for origin in self.cors_origins):
                raise ValueError("CORS_ORIGINS must all start with https:// in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
