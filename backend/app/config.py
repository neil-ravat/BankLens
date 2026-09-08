"""BankLens application configuration.

Loads settings from environment variables using pydantic-settings.
All config is centralized here to avoid scattered env var reads.
"""

from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: str = "local"

    # Database
    database_url: str = (
        "postgresql+asyncpg://banklens:banklens_dev_password@localhost:5432/banklens"
    )

    # LLM (Google Gemini)
    gemini_api_key: str = ""  # Set in .env. Get a key at https://aistudio.google.com.
    gemini_api_key_file: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Auth
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    secret_key_file: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # CORS
    allowed_origins: str = "http://localhost:3000"

    # Object storage
    storage_backend: str = Field(default="local", pattern="^(local|s3|gcs)$")
    uploads_dir: str = "uploads"
    object_storage_bucket: str = ""
    object_storage_prefix: str = "banklens"
    aws_region: str = ""
    gcp_project_id: str = ""
    rabobank_dataset_dir: str = "demo/datasets/rabobank"

    # Observability
    log_level: str = "INFO"
    log_format: str = Field(default="json", pattern="^(json|text)$")

    # App
    app_name: str = "BankLens Intelligence"
    app_version: str = "0.1.0"
    debug: bool = True

    @model_validator(mode="after")
    def load_file_backed_secrets(self) -> "Settings":
        """Support Docker/Kubernetes-style *_FILE secret injection."""
        self.secret_key = _secret_from_file(self.secret_key, self.secret_key_file)
        self.gemini_api_key = _secret_from_file(
            self.gemini_api_key,
            self.gemini_api_key_file,
        )
        return self


def _secret_from_file(current_value: str, file_path: str) -> str:
    """Return a secret read from file_path when configured."""
    if not file_path:
        return current_value
    return Path(file_path).read_text(encoding="utf-8").strip()


settings = Settings()
