"""Heartbeat loop bridge (BRIDGE_DESIGN §6).

POST /bridge/heartbeat setiap interval (default 15 detik). is_online di
sisi server adalah turunan heartbeat (ADR-006), jadi bridge tidak perlu
melacak status koneksi sendiri - cukup kirim terus.
"""

from __future__ import annotations

import asyncio
import platform
from collections.abc import Callable

from app.communication.http_client import BridgeHttpError, HttpClient
from app.core.logging import LoggerBridge


class HeartbeatLoop:
    """Kirim heartbeat periodik sampai shutdown event di-set."""

    def __init__(
        self,
        http: HttpClient,
        device_id: str,
        bridge_version: str,
        interval: float,
        logger: LoggerBridge,
        shutdown: asyncio.Event,
        stats_provider: Callable[[], dict] | None = None,
    ):
        self._http = http
        self._device_id = device_id
        self._bridge_version = bridge_version
        self._interval = interval
        self._logger = logger
        self._shutdown = shutdown
        self._stats_provider = stats_provider
        self.failure_count = 0

    async def run(self) -> None:
        """Loop sampai shutdown. Heartbeat pertama langsung (§12 langkah 4)."""
        while not self._shutdown.is_set():
            await self._send_once()
            try:
                await asyncio.wait_for(self._shutdown.wait(), timeout=self._interval)
            except asyncio.TimeoutError:
                continue

    async def _send_once(self) -> None:
        payload: dict[str, object] = {
            "device_id": self._device_id,
            "bridge_version": self._bridge_version,
            "os": platform.platform(),
        }
        if self._stats_provider:
            try:
                payload["stats"] = self._stats_provider()
            except Exception as exc:  # noqa: BLE001 - stats opsional
                self._logger.warning("Stats provider gagal", extra={"exc": str(exc)})

        try:
            response = await self._http.request("POST", "/api/v1/bridge/heartbeat", payload)
            if response.status_code == 204:
                self.failure_count = 0
                self._logger.debug("Heartbeat terkirim")
            else:
                self.failure_count += 1
                self._logger.warning(
                    "Heartbeat ditolak server",
                    extra={"status": response.status_code, "body": response.text[:200]},
                )
        except BridgeHttpError as exc:
            self.failure_count += 1
            self._logger.warning("Heartbeat gagal", extra={"exc": str(exc)})
