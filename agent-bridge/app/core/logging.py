"""Structured JSON logging (BRIDGE_DESIGN §2, §11).

Setiap baris log adalah JSON ke stderr + file rotasi, memuat correlation_id,
device_id, session_id (bila ada). Bridge lokal, tidak mengirim log ke server.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import sys
import uuid
from pathlib import Path


class JsonFormatter(logging.Formatter):
    """Format record sebagai JSON satu baris (stderr-friendly)."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("correlation_id", "device_id", "session_id"):
            value = getattr(record, key, None)
            if value:
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


LoggerBridge = logging.LoggerAdapter[logging.Logger]


def setup_logging(
    log_path: Path,
    device_id: str,
    level: str = "INFO",
    max_bytes: int = 5 * 1024 * 1024,
    backups: int = 3,
) -> LoggerBridge:
    """Pasang root logger bridge: stderr + rotating file, konteks device_id."""
    log_path.mkdir(parents=True, exist_ok=True)

    formatter = JsonFormatter()
    logger = logging.getLogger("bridge")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    stderr = logging.StreamHandler(sys.stderr)
    stderr.setFormatter(formatter)
    logger.addHandler(stderr)

    file_handler = logging.handlers.RotatingFileHandler(
        log_path / "bridge.log", maxBytes=max_bytes, backupCount=backups, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logging.LoggerAdapter(logger, {"device_id": device_id})


def new_correlation_id() -> str:
    """Correlation_id UUID v4 per command/event flow (§11)."""
    return str(uuid.uuid4())
