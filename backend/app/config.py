"""App settings, read from environment variables or backend/.env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    frontend_origin: str = "http://localhost:5173"

    # Local SQLite by default; set a Postgres URL (Supabase) for shared/deployed use.
    database_url: str = "sqlite:///./pandaview.db"

    jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120


@lru_cache
def get_settings() -> Settings:
    return Settings()
