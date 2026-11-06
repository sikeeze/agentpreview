"""Bridge configuration loader (BRIDGE_DESIGN §2).

Memuat konfigurasi dari file `.env` di config/ bridge (bukan root project)
dengan default yang aman. Semua nilai divalidasi di sini, bukan disebar.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BRIDGE_ROOT = Path(__file__).resolve().parent.parent.parent
CONFIG_FILE = BRIDGE_ROOT / "config" / "bridge.env"


@dataclass(frozen=True)
class BridgeConfig:
    """Konfigurasi runtime bridge.

    server_url: base URL server Laravel (https di produksi, §16 Fase 2).
    device_id / device_token: kredensial dari pairing; token hanya disimpan
        sebagai hash di server, plain hanya di bridge (security/token_store).
    heartbeat_interval: detik antar heartbeat (default 15, §16 Fase 2).
    command_long_poll: detik long-poll GET /bridge/commands (ADR-011).
    command_max_long_poll: batas atas header X-Long-Poll server (60).
    queue_limit: jumlah event maksimal di antrian lokal (default 10.000).
    output_buffer_limit: byte maksimal buffer terminal per session (256 KiB).
    output_chunk_limit: byte maksimal satu chunk output (ADR-012, 32 KiB).
    debounce_ms: window pengumpulan output sebelum dikirim (default 50 ms).
    clock_skew_seconds: toleransi selisih waktu dengan server (±300 detik).
    """

    server_url: str = "http://127.0.0.1:8000"
    device_id: str = ""
    device_token: str = ""
    heartbeat_interval: float = 15.0
    command_long_poll: int = 30
    command_max_long_poll: int = 60
    queue_limit: int = 10_000
    output_buffer_limit: int = 256 * 1024
    output_chunk_limit: int = 32 * 1024
    debounce_ms: int = 50
    clock_skew_seconds: int = 300
    db_path: Path = field(default_factory=lambda: BRIDGE_ROOT / "bridge.db")
    log_path: Path = field(default_factory=lambda: BRIDGE_ROOT / "logs")


class BridgeConfigError(Exception):
    """Konfigurasi bridge tidak valid atau hilang."""


def load_config(config_file: Path = CONFIG_FILE) -> BridgeConfig:
    """Muat konfigurasi dari file env bridge.

    Format: KEY=VALUE per baris, baris diawali '#' diabaikan.
    Variabel environment dengan prefix BRIDGE_ menimpa file.
    """
    if not config_file.exists():
        raise BridgeConfigError(f"File konfigurasi tidak ditemukan: {config_file}")

    values: dict[str, str] = {}
    for raw_line in config_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip().upper()] = value.strip().strip('"').strip("'")

    def get(name: str, default: str) -> str:
        env_name = f"BRIDGE_{name}"
        if env_name in os.environ:
            return os.environ[env_name]
        return values.get(name, default)

    server_url = get("SERVER_URL", BridgeConfig.server_url).rstrip("/")
    device_id = get("DEVICE_ID", "")
    device_token = get("DEVICE_TOKEN", "")

    if not device_id or not device_token:
        raise BridgeConfigError(
            "DEVICE_ID dan DEVICE_TOKEN wajib diisi ( hasil pairing, lihat SETUP.md)"
        )

    return BridgeConfig(
        server_url=server_url,
        device_id=device_id,
        device_token=device_token,
        heartbeat_interval=float(get("HEARTBEAT_INTERVAL", "15")),
        command_long_poll=int(get("COMMAND_LONG_POLL", "30")),
        queue_limit=int(get("QUEUE_LIMIT", "10000")),
        db_path=BRIDGE_ROOT / get("DB_PATH", "bridge.db"),
        log_path=BRIDGE_ROOT / get("LOG_PATH", "logs"),
    )
