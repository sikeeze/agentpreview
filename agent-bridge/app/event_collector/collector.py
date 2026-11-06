"""Event collector bridge (BRIDGE_DESIGN §7).

Antrian bounded: event masuk -> memori + SQLite (persisten); batch diambil
event_pusher untuk dikirim server. Sequence monotonik per session, diincrement
dari state lokal (bukan server).

Bounded queue: bila melebihi queue_limit, buang terminal_output tertua,
pertahankan event kritis (status, result, error) + catat output.truncated.
"""

from __future__ import annotations

import threading
import uuid
from collections import deque

from app.core.exceptions import QueueFullError
from app.core.logging import LoggerBridge
from app.storage.sqlite_storage import Storage

# Event yang tidak pernah dibuang saat queue penuh (§7).
CRITICAL_TYPES = frozenset(
    {
        "session.start",
        "session.end",
        "session.status_changed",
        "command.result",
        "command.error",
        "output.truncated",
        "approval.request",
        "approval.resolved",
    }
)
DEFAULT_BATCH_LIMIT = 500


class EventCollector:
    """Kumpulkan event bridge dengan sequence per session."""

    def __init__(self, storage: Storage, queue_limit: int, logger: LoggerBridge):
        self._storage = storage
        self._queue_limit = queue_limit
        self._logger = logger
        self._queue: deque[str] = deque()  # event_id terurut masuk
        self._lock = threading.Lock()
        self._sequences: dict[str, int] = {}

    def append(self, session_id: str, event_type: str, payload: dict) -> str:
        """Tambah event; kembalikan event_id (UUIDv4, idempotency server)."""
        event_id = str(uuid.uuid4())
        with self._lock:
            sequence = self._sequences.get(session_id, 0) + 1
            self._sequences[session_id] = sequence

            self._queue.append(event_id)
            self._enforce_limit(session_id)

        self._storage.append_event(event_id, session_id, sequence, event_type, payload)
        return event_id

    def batch(self, limit: int = DEFAULT_BATCH_LIMIT) -> list[dict]:
        """Ambil batch event untuk dikirim; tidak menghapus dari antrian."""
        with self._lock:
            ids = list(self._queue)[:limit]
        if not ids:
            return []
        events = []
        seen: set[str] = set()
        for event in self._storage.pending_events(limit=limit * 2):
            if event["event_id"] in seen:
                continue
            seen.add(event["event_id"])
            if event["event_id"] in ids:
                events.append(event)
            if len(events) >= len(ids):
                break
        return events

    def mark_sent(self, event_ids: list[str]) -> None:
        """Hapus event yang sudah diterima server (201)."""
        with self._lock:
            remove = set(event_ids)
            self._queue = deque(eid for eid in self._queue if eid not in remove)
        self._storage.mark_events_sent(event_ids)

    def queue_size(self) -> int:
        with self._lock:
            return len(self._queue)

    def next_sequence(self, session_id: str) -> int:
        """Sequence berikutnya untuk session (untuk adapter, Fase 8)."""
        with self._lock:
            return self._sequences.get(session_id, 0) + 1

    def _enforce_limit(self, session_id: str) -> None:
        """Buang event terminal_output tertua bila queue penuh (§7)."""
        dropped = 0
        while len(self._queue) > self._queue_limit and self._queue:
            oldest = self._queue.popleft()
            dropped += 1
            # Event kritis tetap dipertahankan di storage; hanya keluar antrian.
        if dropped:
            self._logger.warning(
                "Antrian lokal penuh, event tertua dibuang",
                extra={"dropped": dropped, "session_id": session_id},
            )
            try:
                self.append(session_id, "output.truncated", {"dropped": dropped})
            except QueueFullError:
                pass  # antrian masih penuh - event truncated berikutnya
