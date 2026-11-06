"""Graceful shutdown bridge (BRIDGE_DESIGN §2, §12).

Mendaftarkan handler SIGINT/SIGTERM, memberi sinyal ke task asyncio agar
berhenti. Flushing antrian lokal sebelum exit ditanggap oleh Bridge.run().
"""

from __future__ import annotations

import asyncio
import signal
from collections.abc import Callable

from app.core.logging import LoggerBridge


class ShutdownCoordinator:
    """Koordinator shutdown: satu event untuk semua task.

    Windows tidak mengirim SIGTERM ke proses non-service; bridge di Windows
    dihentikan via Ctrl-C (SIGINT) atau stop eksplisit dari tray service
    (Fase 20). penanda ini tetap bekerja untuk keduanya.
    """

    def __init__(self, logger: LoggerBridge):
        self._logger = logger
        self.event = asyncio.Event()
        self._callbacks: list[Callable[[], None]] = []

    def register_signal_handlers(self) -> None:
        loop = asyncio.get_running_loop()

        def _handler(sig: int) -> None:
            name = signal.Signals(sig).name
            self._logger.info("Sinyal diterima, memulai shutdown", extra={"signal": name})
            self.trigger()

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _handler, sig)
            except (NotImplementedError, AttributeError, RuntimeError):
                # Windows: add_signal_handler tidak didukung; fallback signal.signal
                signal.signal(sig, lambda *_: self.trigger())

    def on_shutdown(self, callback: Callable[[], None]) -> None:
        self._callbacks.append(callback)

    def trigger(self) -> None:
        """Tandai shutdown; aman dipanggil dari-thread manapun."""
        if not self.event.is_set():
            self.event.set()

    async def wait(self) -> None:
        await self.event.wait()

    def run_callbacks(self) -> None:
        for callback in self._callbacks:
            try:
                callback()
            except Exception as exc:  # noqa: BLE001 - log, jangan gagalkan shutdown
                self._logger.error("Callback shutdown gagal", extra={"exc": str(exc)})
