"""Test heartbeat loop melawan server live (integration test).

Dijalankan manual setelah `php artisan serve`. Environment:
    BRIDGE_INTEGRATION_SERVER=http://127.0.0.1:8889
    BRIDGE_INTEGRATION_DEVICE=<device uuid>
    BRIDGE_INTEGRATION_TOKEN=<token plain>

Skip bila env tidak diset (CI tanpa server tidak gagal).
"""

from __future__ import annotations

import asyncio
import os
import uuid

import pytest

from app.communication.heartbeat import HeartbeatLoop
from app.communication.http_client import HttpClient
from app.security.hmac import HmacSigner

SERVER = os.environ.get("BRIDGE_INTEGRATION_SERVER")
DEVICE = os.environ.get("BRIDGE_INTEGRATION_DEVICE")
TOKEN = os.environ.get("BRIDGE_INTEGRATION_TOKEN")

pytestmark = pytest.mark.skipif(
    not (SERVER and DEVICE and TOKEN),
    reason="Integration env BRIDGE_INTEGRATION_* tidak diset",
)


class _StderrLogger:
    def _log(self, level: str, msg: str, **extra: object) -> None:
        print(f"[{level}] {msg} {extra}")

    def info(self, msg: str, **extra: object) -> None:
        self._log("info", msg, **extra)

    def warning(self, msg: str, **extra: object) -> None:
        self._log("warn", msg, **extra)

    def debug(self, msg: str, **extra: object) -> None:
        self._log("debug", msg, **extra)

    def error(self, msg: str, **extra: object) -> None:
        self._log("error", msg, **extra)


@pytest.mark.asyncio
async def test_heartbeat_204() -> None:
    signer = HmacSigner(TOKEN if TOKEN else "")
    http = HttpClient(SERVER if SERVER else "", signer, DEVICE if DEVICE else "")
    loop = HeartbeatLoop(
        http,
        DEVICE if DEVICE else "",
        "0.1.0-test",
        interval=3600,  # tidak pernah kedua kalinya
        logger=_StderrLogger(),
        shutdown=asyncio.Event(),
    )

    await loop._send_once()  # noqa: SLF001 - uji satu putaran langsung
    assert loop.failure_count == 0

    await http.close()
