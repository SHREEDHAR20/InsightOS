"""Application configuration.

All settings are environment driven (see `.env.example`).  Secrets are never
hardcoded — sensible development defaults are provided only so the app boots
locally without a `.env` file.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]  # -> backend/

_P = "INSIGHTOS_"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- app ---
    app_name: str = "InsightOS"
    api_prefix: str = "/api"
    debug: bool = False

    # --- security ---
    secret_key: str = Field(
        default="dev-insecure-secret-change-me",
        validation_alias=AliasChoices(f"{_P}SECRET_KEY", "SECRET_KEY"),
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(
        default=60 * 24,
        validation_alias=AliasChoices(f"{_P}ACCESS_TOKEN_EXPIRE_MINUTES",
                                      "ACCESS_TOKEN_EXPIRE_MINUTES"),
    )

    # --- database ---
    database_url: str = Field(
        default=f"sqlite:///{BASE_DIR / 'insightos.db'}",
        validation_alias=AliasChoices(f"{_P}DATABASE_URL", "DATABASE_URL"),
    )

    # --- storage ---
    storage_dir: str = Field(
        default=str(BASE_DIR / "storage"),
        validation_alias=AliasChoices(f"{_P}STORAGE_DIR", "STORAGE_DIR"),
    )
    max_upload_mb: int = Field(
        default=200,
        validation_alias=AliasChoices(f"{_P}MAX_UPLOAD_MB", "MAX_UPLOAD_MB"),
    )
    preview_rows: int = 100

    # --- CORS ---
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias=AliasChoices(f"{_P}CORS_ORIGINS", "CORS_ORIGINS"),
    )

    # --- LLM (OpenAI compatible) ---
    openai_api_key: str = Field(default="", validation_alias=AliasChoices("OPENAI_API_KEY",))
    openai_base_url: str = Field(
        default="https://api.openai.com/v1", validation_alias=AliasChoices("OPENAI_BASE_URL",)
    )
    openai_model: str = Field(default="gpt-4o-mini", validation_alias=AliasChoices("OPENAI_MODEL",))
    llm_timeout: int = Field(
        default=60, validation_alias=AliasChoices(f"{_P}LLM_TIMEOUT", "LLM_TIMEOUT")
    )

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        if not p.is_absolute():
            p = BASE_DIR / p
        return p

    @property
    def uploads_path(self) -> Path:
        return self.storage_path / "uploads"

    @property
    def datasets_path(self) -> Path:
        return self.storage_path / "datasets"

    @property
    def reports_path(self) -> Path:
        return self.storage_path / "reports"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
