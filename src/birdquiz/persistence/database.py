from __future__ import annotations

import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS challenge_runs (
    run_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    nickname TEXT NOT NULL,
    started_at_utc TEXT NOT NULL,
    finished_at_utc TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'challenge',
    total_score INTEGER NOT NULL,
    total_correct INTEGER NOT NULL,
    questions_total INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS upload_queue (
    queue_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE,
    payload_json TEXT NOT NULL,
    key_id TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    next_attempt_at_utc TEXT NOT NULL,
    last_error TEXT,
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY(run_id) REFERENCES challenge_runs(run_id)
);
CREATE TABLE IF NOT EXISTS admin_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    success INTEGER NOT NULL,
    detail TEXT,
    created_at_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runs_score ON challenge_runs(total_score DESC, finished_at_utc ASC);
CREATE INDEX IF NOT EXISTS idx_queue_next_attempt ON upload_queue(next_attempt_at_utc);
"""


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)
        self.connection.execute(
            "INSERT OR IGNORE INTO app_settings(key, value) VALUES ('challenge_enabled', '0')"
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()
