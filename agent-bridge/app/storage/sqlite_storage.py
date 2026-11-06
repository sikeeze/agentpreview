"""SQLite storage bridge (BRIDGE_DESIGN §10).

Tabel:
- local_events: event belum terkirim server (antrian persisten).
- session_state: session aktif untuk pemulihan setelah restart (§12).
- command_state: command sedang berjalan (ack tapi belum result).

WAL mode untuk konkurensi baca/tulis antar task asyncio (thread).
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS local_events (
    event_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    type TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS local_events_session_seq ON local_events(session_id, sequence);

CREATE TABLE IF NOT EXISTS session_state (
    session_id TEXT PRIMARY KEY,
    adapter TEXT NOT NULL,
    project_path TEXT NOT NULL,
    pid INTEGER,
    status TEXT NOT NULL,
    last_sequence INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS command_state (
    command_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT
);
"""


class Storage:
    """Akses SQLite single-connection dengan lock untuk thread-safety."""

    def __init__(self, db_path: Path):
        self._path = db_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(
            db_path, check_same_thread=False, isolation_level=None
        )
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        with self._lock:
            self._conn.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ------------------------------------------------------------------ events

    def append_event(
        self, event_id: str, session_id: str, sequence: int, event_type: str, payload: dict
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO local_events VALUES (?, ?, ?, ?, ?, ?)",
                (event_id, session_id, sequence, event_type, json.dumps(payload), now),
            )

    def mark_events_sent(self, event_ids: list[str]) -> None:
        if not event_ids:
            return
        placeholders = ",".join("?" for _ in event_ids)
        with self._lock:
            self._conn.execute(
                f"DELETE FROM local_events WHERE event_id IN ({placeholders})", event_ids
            )

    def pending_events(self, limit: int = 500) -> Iterator[dict]:
        with self._lock:
            cursor = self._conn.execute(
                "SELECT event_id, session_id, sequence, type, payload FROM local_events "
                "ORDER BY created_at, sequence LIMIT ?",
                (limit,),
            )
            rows = cursor.fetchall()
        for row in rows:
            yield {
                "event_id": row[0],
                "session_id": row[1],
                "sequence": row[2],
                "type": row[3],
                "payload": json.loads(row[4]),
            }

    def pending_event_count(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM local_events").fetchone()
            return int(row[0])

    # --------------------------------------------------------------- sessions

    def save_session(self, session: dict) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO session_state "
                "(session_id, adapter, project_path, pid, status, last_sequence, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    session["session_id"],
                    session["adapter"],
                    session["project_path"],
                    session.get("pid"),
                    session["status"],
                    session.get("last_sequence", 0),
                    session["updated_at"],
                ),
            )

    def load_sessions(self) -> list[dict]:
        with self._lock:
            cursor = self._conn.execute(
                "SELECT session_id, adapter, project_path, pid, status, last_sequence "
                "FROM session_state"
            )
            rows = cursor.fetchall()
        return [
            {
                "session_id": row[0],
                "adapter": row[1],
                "project_path": row[2],
                "pid": row[3],
                "status": row[4],
                "last_sequence": row[5],
            }
            for row in rows
        ]

    def delete_session(self, session_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM session_state WHERE session_id = ?", (session_id,))

    # --------------------------------------------------------------- commands

    def save_command(self, command_id: str, session_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO command_state VALUES (?, ?, ?, ?)",
                (command_id, session_id, status, now),
            )

    def delete_command(self, command_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM command_state WHERE command_id = ?", (command_id,))
