"""Application settings loaded from environment variables or .env."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class HummingEASettings(BaseSettings):
    """Runtime configuration for HummingEA."""

    model_config = SettingsConfigDict(
        env_prefix="HUMMINGEA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "127.0.0.1"
    port: int = 8088
    trading_mode: str = "paper"
    db_path: str = "data/hummingea.db"
    mt5_common_dir: str = ""
    hummingbot_api_url: str = "http://127.0.0.1:8001"

    def resolved_db_path(self) -> Path:
        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def resolved_mt5_common_dir(self) -> Path:
        if self.mt5_common_dir.strip():
            path = Path(self.mt5_common_dir.strip())
        else:
            path = Path("data/mt5_common")
        path.mkdir(parents=True, exist_ok=True)
        return path
