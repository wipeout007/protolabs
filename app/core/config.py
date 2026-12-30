"""Runtime settings, overridable through BOXPACK_* environment variables or a .env file."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_CATALOGUE = Path(__file__).resolve().parent.parent / "catalogue" / "boxes.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BOXPACK_", env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    max_packages: int = Field(default=1000, ge=1)
    max_body_bytes: int = Field(default=1_048_576, ge=1)
    docs_enabled: bool = True
    catalogue_path: Path = DEFAULT_CATALOGUE
