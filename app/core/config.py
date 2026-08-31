"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "dev-only-change-me-0123456789abcdef0123456789abcdef"


def _default_font_path(*candidates: str) -> Path:
    return next((Path(path) for path in candidates if Path(path).is_file()), Path(candidates[0]))


DEFAULT_REPORT_ARABIC_FONT_PATH = _default_font_path(
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/google-droid-sans-fonts/DroidKufi-Regular.ttf",
    "/usr/share/fonts/google-noto-vf/NotoSansArabic[wght].ttf",
)
DEFAULT_REPORT_LATIN_FONT_PATH = _default_font_path(
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
)


class Settings(BaseSettings):
    """Runtime configuration for the application."""

    app_name: str = "SMARTSCHOOL API"
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    app_version: str = "3.2.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+asyncpg://smartschool:smartschool@localhost:5432/smartschool"
    secret_key: SecretStr = Field(default=SecretStr(DEFAULT_SECRET_KEY), min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    refresh_token_expire_days: int = Field(default=7, gt=0)
    session_inactivity_minutes: int = Field(default=30, gt=0)
    login_rate_limit_attempts: int = Field(default=5, gt=0)
    login_rate_limit_window_seconds: int = Field(default=300, gt=0)
    teacher_role_name: str = Field(default="Teacher", min_length=1, max_length=50)
    guardian_role_name: str = Field(default="Guardian", min_length=1, max_length=50)
    attachment_storage_dir: Path = Path("/tmp/smartschool-attachments")
    attachment_max_size_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    report_font_path: Path = DEFAULT_REPORT_ARABIC_FONT_PATH
    report_latin_font_path: Path = DEFAULT_REPORT_LATIN_FONT_PATH
    sql_echo: bool = False
    log_level: Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"] = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SMARTSCHOOL_",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Normalize the API prefix used to mount all versioned routes."""
        if not value.startswith("/"):
            raise ValueError("api_v1_prefix must start with '/'")
        return value.rstrip("/") or "/"

    @field_validator("database_url")
    @classmethod
    def validate_async_database_url(cls, value: str) -> str:
        """Require an async SQLAlchemy driver supported by this project."""
        supported_prefixes = ("postgresql+asyncpg://", "sqlite+aiosqlite://")
        if not value.startswith(supported_prefixes):
            raise ValueError("database_url must use postgresql+asyncpg or sqlite+aiosqlite")
        return value

    @field_validator("attachment_storage_dir")
    @classmethod
    def normalize_attachment_storage_dir(cls, value: Path) -> Path:
        return value.expanduser().resolve()

    @field_validator("report_font_path")
    @classmethod
    def normalize_report_font_path(cls, value: Path) -> Path:
        return value.expanduser().resolve()

    @field_validator("report_latin_font_path")
    @classmethod
    def normalize_report_latin_font_path(cls, value: Path) -> Path:
        return value.expanduser().resolve()

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        """Prevent production from starting with the development secret."""
        if (
            self.environment in {"staging", "production"}
            and self.secret_key.get_secret_value() == DEFAULT_SECRET_KEY
        ):
            raise ValueError("SMARTSCHOOL_SECRET_KEY must be changed outside local environments")
        if self.environment in {"staging", "production"} and not self.database_url.startswith(
            "postgresql+asyncpg://"
        ):
            raise ValueError("PostgreSQL is required in staging and production")
        required_role_names = ("Admin", self.teacher_role_name, self.guardian_role_name)
        if len({name.casefold() for name in required_role_names}) != len(required_role_names):
            raise ValueError("Required role names must be distinct")
        return self

    @property
    def required_role_names(self) -> tuple[str, str, str]:
        """Return the immutable roles that every application database must contain."""
        return ("Admin", self.teacher_role_name, self.guardian_role_name)


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()
