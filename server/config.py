"""Конфигурация сервера синхронизации."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class ServerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CLIPSYNC_SERVER_", env_file=".env")

    database_url: str = "postgresql+asyncpg://clipsync:clipsync@localhost/clipsync"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
