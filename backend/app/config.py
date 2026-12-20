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

    # Media storage: "local" keeps files in media_dir (development); "supabase" is added for deployment (M9).
    storage_backend: str = "local"
    media_dir: str = "media"
    # Public base URL of this API, used to build signed media links.
    api_base_url: str = "http://localhost:8000"
    media_url_ttl_seconds: int = 3600
    max_upload_mb: int = 15  # per photo
    # Inspection evidence: walkthrough videos are uploaded in chunks.
    max_video_mb: int = 400
    max_video_seconds: int = 300  # 5 minutes
    upload_chunk_mb: int = 8


@lru_cache
def get_settings() -> Settings:
    return Settings()
