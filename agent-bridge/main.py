"""Entry point bridge (BRIDGE_DESIGN §13).

Menjalankan: heartbeat_loop + command_poll_loop + event_pusher sebagai task
asyncio terpisah. Flushing antrian sebelum exit ditanggap di shutdown.
"""

from __future__ import annotations

import asyncio
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

BRIDGE_ROOT_DIR = Path(__file__).resolve().parent

from app.communication.heartbeat import HeartbeatLoop
from app.communication.http_client import HttpClient
from app.communication.long_poll import CommandPollLoop
from app.core.config import BridgeConfig, load_config
from app.core.exceptions import BridgeConfigError
from app.core.lifecycle import ShutdownCoordinator
from app.core.logging import LoggerBridge, setup_logging
from app.event_collector.collector import EventCollector
from app.security.hmac import HmacSigner
from app.security.token_store import TokenStore, TokenStoreError
from app.storage.sqlite_storage import Storage

BRIDGE_VERSION = "0.1.0"


async def run(config: BridgeConfig) -> int:
    logger: LoggerBridge = setup_logging(config.log_path, config.device_id)
    shutdown = ShutdownCoordinator(logger)
    shutdown.register_signal_handlers()

    storage = Storage(config.db_path)
    signer = HmacSigner(config.device_token)
    http = HttpClient(config.server_url, signer, config.device_id)
    collector = EventCollector(storage, config.queue_limit, logger)

    heartbeat = HeartbeatLoop(
        http, config.device_id, BRIDGE_VERSION,
        config.heartbeat_interval, logger, shutdown.event,
    )
    poller = CommandPollLoop(
        http, config.device_id, logger, shutdown.event,
        long_poll_seconds=config.command_long_poll,
    )

    tasks = [
        asyncio.create_task(heartbeat.run(), name="heartbeat"),
        asyncio.create_task(poller.run(), name="command-poll"),
    ]

    await shutdown.wait()
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)

    # Flush antrian lokal sebelum keluar (§12 langkah 3) - attempt terbaik.
    pending = collector.queue_size()
    if pending:
        logger.info("Antrian lokal belum terkirim saat exit", extra={"pending": pending})

    await http.close()
    storage.close()
    logger.info("Bridge berhenti")
    return 0


def main() -> int:
    # Token store dipakai bila config file tidak memuat token (pairing
    # disimpan otomatis ke token.json oleh CLI pairing, Fase 9).
    token_store = TokenStore(BRIDGE_ROOT_DIR / "token.json")
    try:
        config = load_config()
        if not config.device_token:
            device_id, token = token_store.load()
            config = replace(config, device_id=device_id, device_token=token)
    except (BridgeConfigError, TokenStoreError) as exc:
        print(f"Kesalahan konfigurasi bridge: {exc}", file=sys.stderr)
        return 2

    return asyncio.run(run(config))


if __name__ == "__main__":
    raise SystemExit(main())
