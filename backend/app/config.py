"""Application configuration loaded from environment variables / .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed runtime settings for CropCast backend."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "CropCast API"
    api_prefix: str = "/api/v1"

    # Authentication
    jwt_secret_key: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080  # 7 days

    # Database (Supabase PostgreSQL in prod, SQLite fallback for local dev/tests)
    database_url: str = "sqlite:///./cropcast_dev.db"

    # Photo storage adapter ("local" or "supabase")
    storage_backend: str = "local"
    local_storage_dir: str = "./local_uploads"

    # Supabase Storage configuration
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "cropcast-photos"
    supabase_signed_url_seconds: int = 3600

    # Upload limits (proposal Section 10: compress photos)
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB hard cap

    # Weather API
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"

    # Optional SMTP email delivery for signup OTP verification (e.g. Gmail App Password / Brevo)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    otp_expire_minutes: int = 10

    # CORS
    cors_origins: str = "*"

    # Starting crop threshold & guide configuration
    crop_rules_path: Path = Path(__file__).resolve().parent / "data" / "crop_rules.json"
    crop_guide_path: Path = Path(__file__).resolve().parent / "data" / "crop_guide.json"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        return origins or ["*"]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
