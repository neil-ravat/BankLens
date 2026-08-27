"""BankLens application configuration.

Loads settings from environment variables using pydantic-settings.
All config is centralized here to avoid scattered env var reads.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Database ───
    database_url: str = (
        "postgresql+asyncpg://banklens:banklens_dev_password@localhost:5432/banklens"
    )

    # ─── LLM (Google Gemini) ───
    gemini_api_key: str = ""  # Set in .env — get free key at https://aistudio.google.com
    gemini_model: str = "gemini-2.5-flash"

    # ─── Auth ───
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # ─── CORS ───
    allowed_origins: str = "http://localhost:3000"

    # ─── App ───
    app_name: str = "BankLens Intelligence"
    app_version: str = "0.1.0"
    debug: bool = True


settings = Settings()
