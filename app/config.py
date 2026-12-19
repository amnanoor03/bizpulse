from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All app settings, read from the .env file."""

    database_url: str
    secret_key: str
    jwt_expire_hours: int = 24
    storage_dir: Path = Path("storage")
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    app_env: str = "development"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def use_current_postgres_scheme(cls, value: str) -> str:
        """Some hosts give 'postgres://', which SQLAlchemy no longer accepts."""
        if value.startswith("postgres://"):
            return "postgresql://" + value[len("postgres://"):]
        return value


settings = Settings()