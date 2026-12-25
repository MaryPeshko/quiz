from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "etc/birdquiz/env"), extra="ignore")

    app_env: str = "development"
    birdquiz_device_id: str = "birdquiz-pi-01"
    birdquiz_admin_pin: str = Field(min_length=4, max_length=4, pattern=r"^[0-9]{4}$")
    birdquiz_database_path: str = "data/birdquiz.sqlite3"
    birdquiz_csv_path: str = "data/leaderboard.csv"
    birdquiz_freeplay_events_path: str = "data/freeplay_events.jsonl"
    birdquiz_challenge_events_path: str = "data/challenge_events.jsonl"
    birdquiz_csp_mode: str | None = None

    @property
    def database_path(self) -> Path:
        if self.app_env == "production":
            return Path("/var/lib/birdquiz/birdquiz.sqlite3")
        return Path(self.birdquiz_database_path)

    @property
    def freeplay_events_path(self) -> Path:
        return Path(self.birdquiz_freeplay_events_path)

    @property
    def challenge_events_path(self) -> Path:
        return Path(self.birdquiz_challenge_events_path)

    @property
    def csp_mode(self) -> Literal["strict", "relaxed", "off"]:
        if self.birdquiz_csp_mode is None or self.birdquiz_csp_mode == "":
            return "strict" if self.app_env == "production" else "relaxed"
        mode = self.birdquiz_csp_mode.strip().lower()
        if mode not in {"strict", "relaxed", "off"}:
            raise ValueError("birdquiz_csp_mode must be one of: strict, relaxed, off")
        return mode


def load_settings() -> Settings:
    return Settings()
