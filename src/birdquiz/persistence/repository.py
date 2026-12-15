from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .database import Database


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class LeaderboardRepository:
    def __init__(self, database: Database, csv_path: str | Path) -> None:
        self.database = database
        self.csv_path = Path(csv_path)
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)

    def challenge_enabled(self) -> bool:
        row = self.database.connection.execute(
            "SELECT value FROM app_settings WHERE key = 'challenge_enabled'"
        ).fetchone()
        return row is not None and row["value"] == "1"

    def set_challenge_enabled(self, enabled: bool) -> None:
        with self.database.connection:
            self.database.connection.execute(
                "UPDATE app_settings SET value = ? WHERE key = 'challenge_enabled'",
                ("1" if enabled else "0",),
            )

    def nickname_used(self, nickname: str) -> bool:
        row = self.database.connection.execute(
            "SELECT 1 FROM challenge_runs WHERE nickname = ? LIMIT 1", (nickname,)
        ).fetchone()
        return row is not None

    def save_run(self, payload: dict) -> None:
        if self.nickname_used(payload["nickname"]):
            raise ValueError("Nickname is already used")
        with self.database.connection:
            self.database.connection.execute(
                """INSERT INTO challenge_runs
                (run_id, device_id, nickname, started_at_utc, finished_at_utc, mode,
                 total_score, total_correct, questions_total, payload_json, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    payload["run_id"], payload["device_id"], payload["nickname"],
                    payload["started_at_utc"], payload["finished_at_utc"], payload["mode"],
                    payload["total_score"], payload["total_correct"], payload["questions_total"],
                    json.dumps(payload, ensure_ascii=False), utc_now(),
                ),
            )
            self.database.connection.execute(
                """INSERT INTO upload_queue
                (queue_id, run_id, payload_json, key_id, attempt_count, next_attempt_at_utc,
                 last_error, created_at_utc, updated_at_utc)
                VALUES (?, ?, ?, NULL, 0, ?, NULL, ?, ?)""",
                (
                    payload["run_id"] + "-queue", payload["run_id"],
                    json.dumps(payload, ensure_ascii=False), utc_now(), utc_now(), utc_now(),
                ),
            )
        self.export_csv()

    def top_10(self) -> list[dict]:
        rows = self.database.connection.execute(
            """SELECT nickname, total_score, finished_at_utc
               FROM challenge_runs
               WHERE mode = 'challenge'
               ORDER BY total_score DESC, finished_at_utc ASC
               LIMIT 10"""
        ).fetchall()
        return [dict(row) for row in rows]

    def placement(self, run_id: str) -> int:
        row = self.database.connection.execute(
            """SELECT 1 + COUNT(*) AS place
               FROM challenge_runs
               WHERE mode = 'challenge' AND (
                   total_score > (SELECT total_score FROM challenge_runs WHERE run_id = ?)
                   OR (total_score = (SELECT total_score FROM challenge_runs WHERE run_id = ?)
                       AND finished_at_utc < (SELECT finished_at_utc FROM challenge_runs WHERE run_id = ?))
               )""",
            (run_id, run_id, run_id),
        ).fetchone()
        return int(row["place"])

    def export_csv(self) -> None:
        rows = self.top_10()
        import csv
        with self.csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["nickname", "total_score", "finished_at_utc"])
            writer.writeheader()
            writer.writerows(rows)

    def log_admin(self, action: str, success: bool, detail: str | None = None) -> None:
        with self.database.connection:
            self.database.connection.execute(
                "INSERT INTO admin_logs(action, success, detail, created_at_utc) VALUES (?, ?, ?, ?)",
                (action, int(success), detail, utc_now()),
            )
