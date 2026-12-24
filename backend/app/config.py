"""App settings, read from environment variables or backend/.env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    # Website address(es) allowed to call the API; several can be given, separated by commas.
    frontend_origin: str = "http://localhost:5173"
    # Show the one-tap demo logins on the login page. Off in production unless switched on (online demo).
    show_demo_accounts: bool | None = None

    # Local SQLite by default; set a Postgres URL (Supabase) for shared/deployed use.
    database_url: str = "sqlite:///./pandaview.db"

    jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120

    # Media storage: "local" keeps files in media_dir (development); "supabase" uses a private bucket (online).
    storage_backend: str = "local"
    supabase_url: str = ""
    supabase_service_key: str = ""  # secret: only ever set on the server, never in the website or git
    supabase_bucket: str = "pandaview-media"
    media_dir: str = "media"
    # Public base URL of this API, used to build signed media links.
    api_base_url: str = "http://localhost:8000"
    media_url_ttl_seconds: int = 3600
    max_upload_mb: int = 15  # per photo
    # Inspection evidence: walkthrough videos are uploaded in chunks.
    max_video_mb: int = 400
    max_video_seconds: int = 300  # 5 minutes
    upload_chunk_mb: int = 8

    # Analysis (M4): "mock" works offline and free; real providers plug in behind the same interface (M10).
    analysis_provider: str = "mock"  # mock | gemini (Gemini falls back to the mock, D-024)
    gemini_api_key: str = ""  # secret: backend/.env locally, Render's Environment online; never in git
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_min_interval_s: float = 4.0  # space requests out to stay under the free per-minute limit

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip()]

    @property
    def demo_accounts_visible(self) -> bool:
        if self.show_demo_accounts is not None:
            return self.show_demo_accounts
        return self.environment != "production"

    @property
    def sqlalchemy_url(self) -> str:
        """Hosts hand out postgres:// or postgresql:// URLs; SQLAlchemy needs the psycopg (v3) driver named."""
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url
    analysis_worker: bool = True  # run queued jobs in a background thread of the API process
    frame_interval_s: float = 2.5  # take a still from videos this often
    max_frames_per_video: int = 120


@lru_cache
def get_settings() -> Settings:
    return Settings()
