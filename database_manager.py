"""Small thread-safe SQLite manager for the visible keyboard test app."""

import sqlite3
import threading
from typing import Dict, List, Optional


class SQLiteLocalDB:
    def __init__(self, db_path: str = "keyboard_events.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = sqlite3.connect(
            self.db_path, check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS keyboard_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    key_code INTEGER NOT NULL,
                    key_name TEXT NOT NULL,
                    character TEXT DEFAULT '',
                    modifiers TEXT DEFAULT '',
                    modifiers_json TEXT DEFAULT '[]',
                    app_context TEXT DEFAULT '',
                    duration REAL NOT NULL DEFAULT 0.0
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_keyboard_events_timestamp "
                "ON keyboard_events(timestamp)"
            )
            self._conn.commit()

    def insert_event(self, event: Dict) -> int:
        required = ("timestamp", "event_type", "key_code", "key_name")
        missing = [field for field in required if field not in event]
        if missing:
            raise ValueError(f"Missing required event fields: {', '.join(missing)}")

        with self._lock:
            cursor = self._conn.execute(
                """
                INSERT INTO keyboard_events (
                    timestamp, event_type, key_code, key_name, character,
                    modifiers, modifiers_json, app_context, duration
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["timestamp"],
                    event["event_type"],
                    int(event["key_code"]),
                    event["key_name"],
                    event.get("character", ""),
                    event.get("modifiers", ""),
                    event.get("modifiers_json", "[]"),
                    event.get("app_context", ""),
                    float(event.get("duration", 0.0)),
                ),
            )
            self._conn.commit()
            return int(cursor.lastrowid)

    def get_all_events(self, offset: int = 0, limit: int = 200) -> List[Dict]:
        offset = max(0, int(offset))
        limit = max(1, min(int(limit), 1000))
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM keyboard_events
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            return [dict(row) for row in rows]

    def search_events(self, search_text: str, limit: int = 500) -> List[Dict]:
        limit = max(1, min(int(limit), 1000))
        pattern = f"%{search_text.strip()}%"
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM keyboard_events
                WHERE key_name LIKE ?
                   OR character LIKE ?
                   OR event_type LIKE ?
                   OR modifiers LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (pattern, pattern, pattern, pattern, limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
