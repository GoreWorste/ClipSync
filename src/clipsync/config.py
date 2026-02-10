"""Конфигурация приложения."""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_data_dir() -> Path:
    base = Path.home() / ".clipsync"
    base.mkdir(parents=True, exist_ok=True)
    return base


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLIPSYNC_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    data_dir: Path = Field(default_factory=_default_data_dir)
    db_path: Optional[Path] = None  # default: data_dir / "clipsync.db"
    max_history: int = 500
    sync_server_url: Optional[str] = None
    sync_enabled: bool = False
    encryption_enabled: bool = True
    hotkey_toggle: str = "Ctrl+Shift+V"
    log_level: str = "INFO"
    log_file: Optional[Path] = None  # например data_dir / "clipsync.log"

    @property
    def database_url(self) -> str:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.db_path or (self.data_dir / "clipsync.db")
        return f"sqlite+aiosqlite:///{path}"
