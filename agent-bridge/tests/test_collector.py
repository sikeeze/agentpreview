"""Test event collector (BRIDGE_DESIGN §7)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.event_collector.collector import CRITICAL_TYPES, EventCollector
from app.storage.sqlite_storage import Storage


@pytest.fixture()
def collector(tmp_path: Path) -> EventCollector:
    storage = Storage(tmp_path / "bridge.db")
    logger = type("L", (), {"warning": lambda *a, **k: None, "info": lambda *a, **k: None, "debug": lambda *a, **k: None, "error": lambda *a, **k: None})()
    yield EventCollector(storage, queue_limit=10, logger=logger)
    storage.close()


def test_append_assigns_sequence(collector: EventCollector) -> None:
    collector.append("sess-1", "terminal_output", {"n": 1})
    collector.append("sess-1", "terminal_output", {"n": 2})
    collector.append("sess-2", "session.start", {})

    assert collector.next_sequence("sess-1") == 3
    assert collector.next_sequence("sess-2") == 2


def test_batch_and_mark_sent(collector: EventCollector) -> None:
    collector.append("sess-1", "session.start", {})
    collector.append("sess-1", "terminal_output", {"chunk": 1})
    collector.append("sess-1", "terminal_output", {"chunk": 2})

    batch = collector.batch(limit=2)
    assert len(batch) == 2
    assert collector.queue_size() == 3

    collector.mark_sent([e["event_id"] for e in batch])
    assert collector.queue_size() == 1
    remaining = collector.batch()
    assert remaining[0]["payload"] == {"chunk": 2}


def test_sequence_monotonic_per_session(collector: EventCollector) -> None:
    id1 = collector.append("sess-1", "terminal_output", {})
    id2 = collector.append("sess-1", "terminal_output", {})
    events = {e["event_id"]: e for e in collector.batch()}
    assert events[id1]["sequence"] == 1
    assert events[id2]["sequence"] == 2


def test_critical_types_dipertahankan() -> None:
    assert "session.start" in CRITICAL_TYPES
    assert "command.result" in CRITICAL_TYPES
    assert "terminal_output" not in CRITICAL_TYPES


def test_event_id_unik(collector: EventCollector) -> None:
    id1 = collector.append("sess-1", "terminal_output", {})
    id2 = collector.append("sess-1", "terminal_output", {})
    assert id1 != id2
    assert len(id1) == 36  # UUID v4
