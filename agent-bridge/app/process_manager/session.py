"""Session manager bridge (BRIDGE_DESIGN S4/S5).

Mengikat PtyProcess + terminal pipeline (debounce/redact/chunk) + storage.
Satu Session = satu process CLI yang sedang berjalan + antrian event.

Lifecycle (STATE_MACHINES S3):
    created -> starting -> running -> stopping -> stopped
                                 \-> crashed
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import uuid4

from app.core.exceptions import AdapterError
from app.core.logging import LoggerBridge
from app.process_manager.pty import PtyProcess
from app.storage.sqlite_storage import Storage
from app.terminal.pipeline import (
    CHUNK_LIMIT,
    Debouncer,
    OutputBuffer,
    chunk,
    decode,
    redact,
)

DEBOUNCE_WINDOW_MS = 50
OUTPUT_BUFFER_LIMIT = 256 * 1024
DEFAULT_COLS = 120
DEFAULT_ROWS = 40


class TerminalSession:
    """Satu sesi terminal: PTY + pipeline + persistensi event."""

    def __init__(
        self,
        command: list[str],
        cwd: Path,
        storage: Storage | None = None,
        logger: LoggerBridge | None = None,
        cols: int = DEFAULT_COLS,
        rows: int = DEFAULT_ROWS,
        session_id: str | None = None,
        on_event: Callable[[dict], Awaitable[None]] | None = None,
    ):
        self.session_id = session_id if session_id else uuid4().hex
        self._command = command
        self._cwd = cwd
        self._logger = logger
        self._storage = storage
        self._on_event = on_event
        self._state = "created"
        self._pty: PtyProcess | None = None
        self._buffer = OutputBuffer(limit=OUTPUT_BUFFER_LIMIT)
        self._event_queue: asyncio.Queue[dict] | None = None
        self._debouncer: Debouncer | None = None
        self._started_at = 0.0
        self._pid: int | None = None
        self._cols = cols
        self._rows = rows

    @property
    def lifecycle_state(self) -> str:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state == "running"

    @property
    def pid(self) -> int | None:
        return self._pid

    @property
    def command(self) -> list[str]:
        return list(self._command)

    @property
    def buffer_snapshot(self) -> str:
        """Snapshot output buffer (untuk tail/replay)."""
        return self._buffer.snapshot()

    async def start(self) -> str:
        """Mulai session: spawn PTY, pipeline, event queue."""
        if self._state != "created":
            raise AdapterError("Session tidak bisa start dari state " + self._state)
        self._state = "starting"
        self._event_queue = asyncio.Queue(maxsize=1000)
        self._started_at = time.time()
        self._debouncer = Debouncer(
            window_ms=DEBOUNCE_WINDOW_MS,
            on_flush=self._handle_flush,
        )
        self._pty = PtyProcess(
            command=self._command,
            cwd=self._cwd,
            cols=self._cols,
            rows=self._rows,
            logger=self._logger,
            on_output=self._handle_pty_output,
        )
        try:
            self._pid = await self._pty.start()
        except AdapterError:
            self._state = "crashed"
            raise
        self._state = "running"
        if self._storage:
            self._storage.save_session(
                {
                    "session_id": self.session_id,
                    "command": " ".join(self._command),
                    "pid": self._pid,
                    "started_at": self._started_at,
                }
            )
        return self.session_id

    async def stop(self) -> None:
        """Hentikan session: kill PTY, flush pipeline, kirim event exit."""
        if self._state in ("stopped", "stopping"):
            return
        self._state = "stopping"
        exit_code = self._pty.exit_code if self._pty else None
        if self._pty:
            await self._pty.stop()
        if self._debouncer:
            await self._debouncer.cancel()
        await self._emit_exit(exit_code)
        self._state = "stopped"

    async def write_input(self, data: str) -> None:
        """Kirim input ke stdin process."""
        if not self._pty:
            raise AdapterError("Session belum start")
        await self._pty.write(data)

    async def resize(self, rows: int, cols: int) -> None:
        if not self._pty:
            raise AdapterError("Session belum start")
        await self._pty.resize(rows, cols)

    async def interrupt(self) -> None:
        """Ctrl+C, tunggu 3 detik, kill (BRIDGE_DESIGN S4)."""
        if self._pty:
            await self._pty.interrupt()

    async def _handle_pty_output(self, data: bytes) -> None:
        """Feed output PTY ke debouncer (belum di-redact)."""
        if self._debouncer:
            self._debouncer.feed(decode(data))

    async def _handle_flush(self, text: str) -> None:
        """Debounce flush: redact, chunk, buffer, emit event."""
        safe = redact(text)
        self._buffer.append(safe)
        if len(safe.encode("utf-8")) <= CHUNK_LIMIT:
            await self._emit_event("terminal_output", safe)
            return
        for piece in chunk(safe):
            await self._emit_event("terminal_output", piece)

    async def _emit_event(self, event_type: str, data: str) -> None:
        event = {
            "type": event_type,
            "session_id": self.session_id,
            "data": data,
            "timestamp": time.time(),
        }
        if self._event_queue is not None:
            try:
                self._event_queue.put_nowait(event)
            except asyncio.QueueFull:
                pass
        if self._on_event:
            try:
                await self._on_event(event)
            except Exception as exc:
                if self._logger:
                    self._logger.warning("Event handler gagal", exc=exc)

    async def _emit_exit(self, exit_code: int | None) -> None:
        await self._emit_event(
            "session_exit",
            '{"exit_code": ' + str(exit_code) + '}',
        )

    def pop_event(self) -> dict | None:
        """Ambil event dari antrian (non-blocking)."""
        if self._event_queue is not None and not self._event_queue.empty():
            return self._event_queue.get_nowait()
        return None

    async def flush_pending(self) -> None:
        """Kirim event yang tertahan di antrian (dipanggil loop utama)."""
        if self._event_queue is None or self._on_event is None:
            return
        while not self._event_queue.empty():
            event = self._event_queue.get_nowait()
            try:
                await self._on_event(event)
            except Exception as exc:
                if self._logger:
                    self._logger.warning("Event handler gagal", exc=exc)


class SessionManager:
    """Registry session aktif (session_id -> TerminalSession).

    Beberapa CLI bisa berjalan bersamaan (mis. Claude + Codex); setiap
    session punya PTY dan pipeline sendiri.
    """

    def __init__(
        self,
        storage: Storage | None = None,
        logger: LoggerBridge | None = None,
    ):
        self._sessions: dict[str, TerminalSession] = {}
        self._storage = storage
        self._logger = logger

    @property
    def active(self) -> list[str]:
        return [sid for sid, s in self._sessions.items() if s.is_running]

    def get(self, session_id: str) -> TerminalSession | None:
        return self._sessions.get(session_id)

    async def start_session(
        self,
        command: list[str],
        cwd: Path,
        cols: int = DEFAULT_COLS,
        rows: int = DEFAULT_ROWS,
        on_event: Callable[[dict], Awaitable[None]] | None = None,
    ) -> TerminalSession:
        """Buat dan mulai session baru."""
        session = TerminalSession(
            command=command,
            cwd=cwd,
            storage=self._storage,
            logger=self._logger,
            cols=cols,
            rows=rows,
            on_event=on_event,
        )
        await session.start()
        self._sessions[session.session_id] = session
        return session

    async def stop_session(self, session_id: str) -> None:
        """Hentikan session (graceful) dan keluarkan dari registry."""
        session = self._sessions.get(session_id)
        if session:
            await session.stop()
            self._sessions.pop(session_id, None)

    async def stop_all(self) -> None:
        """Hentikan seluruh session aktif (dipanggil saat shutdown)."""
        ids = list(self._sessions.keys())
        for sid in ids:
            await self.stop_session(sid)
