"""Command long-poll loop bridge (BRIDGE_DESIGN §6, ADR-011).

GET /bridge/commands dengan header X-Long-Poll (default 30, max 60). Saat
command tersedia, kirim ke dispatcher (Fase 13); langsung mulai poll baru.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from app.communication.http_client import BridgeHttpError, HttpClient
from app.core.logging import LoggerBridge


class CommandPollLoop:
    """Poll command dari server sampai shutdown."""

    def __init__(
        self,
        http: HttpClient,
        device_id: str,
        logger: LoggerBridge,
        shutdown: asyncio.Event,
        long_poll_seconds: int = 30,
        on_command: Callable[[dict], Awaitable[None]] | None = None,
    ):
        self._http = http
        self._device_id = device_id
        self._logger = logger
        self._shutdown = shutdown
        self._long_poll = min(long_poll_seconds, 60)
        self._on_command = on_command
        self.received_count = 0

    async def run(self) -> None:
        while not self._shutdown.is_set():
            await self._poll_once()

    async def _poll_once(self) -> None:
        params = {"device_id": self._device_id}
        headers = {"X-Long-Poll": str(self._long_poll)}
        try:
            response = await self._http.request(
                "GET", "/api/v1/bridge/commands", params=params, headers=headers
            )
        except BridgeHttpError as exc:
            self._logger.warning("Command poll gagal", extra={"exc": str(exc)})
            await asyncio.sleep(5)
            return

        if response.status_code != 200:
            # 404 berarti endpoint command belum tersedia (preview Fase 13);
            # jangan banjiri log - level debug.
            self._logger.debug(
                "Command poll tidak tersedia",
                extra={"status": response.status_code, "body": response.text[:200]},
            )
            await asyncio.sleep(self._unavailable_delay())
            return

        try:
            data = response.json().get("data", [])
        except ValueError:
            self._logger.warning("Command poll response bukan JSON valid")
            await asyncio.sleep(5)
            return

        if data:
            self.received_count += len(data)
            self._logger.info("Command diterima", extra={"count": len(data)})
            if self._on_command:
                for command in data:
                    await self._on_command(command)

    @staticmethod
    def _unavailable_delay() -> float:
        """Delay poll ulang saat endpoint belum tersedia (backoff ringan)."""
        return 30.0
