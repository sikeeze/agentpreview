"""Test config loader (BRIDGE_DESIGN §2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config import BridgeConfigError, load_config

VALID = """
SERVER_URL=http://localhost:8000/
DEVICE_ID=01a1a9fd-cf06-71ff-be92-b94710087541
DEVICE_TOKEN=tokenplain
HEARTBEAT_INTERVAL=20
QUEUE_LIMIT=5000
"""


def test_load_valid(tmp_path: Path) -> None:
    config_file = tmp_path / "bridge.env"
    config_file.write_text(VALID, encoding="utf-8")

    config = load_config(config_file)

    assert config.server_url == "http://localhost:8000"
    assert config.device_id == "01a1a9fd-cf06-71ff-be92-b94710087541"
    assert config.device_token == "tokenplain"
    assert config.heartbeat_interval == 20.0
    assert config.queue_limit == 5000


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(BridgeConfigError):
        load_config(tmp_path / "nonexistent.env")


def test_missing_credentials(tmp_path: Path) -> None:
    config_file = tmp_path / "bridge.env"
    config_file.write_text("SERVER_URL=http://localhost:8000\n", encoding="utf-8")

    with pytest.raises(BridgeConfigError, match="DEVICE_ID"):
        load_config(config_file)


def test_comments_and_quotes(tmp_path: Path) -> None:
    config_file = tmp_path / "bridge.env"
    config_file.write_text(
        '# komentar\nSERVER_URL = "http://localhost:9999" \nDEVICE_ID=id\nDEVICE_TOKEN=tk\n',
        encoding="utf-8",
    )
    config = load_config(config_file)
    assert config.server_url == "http://localhost:9999"
