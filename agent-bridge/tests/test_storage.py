"""Test SQLite storage bridge (BRIDGE_DESIGN §10)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.storage.sqlite_storage import Storage


@pytest.fixture()
def storage(tmp_path: Path) -> Storage:
    store = Storage(tmp_path / "bridge.db")
    yield store
    store.close()


def test_append_and_pending(storage: Storage) -> None:
    storage.append_event("ev-1", "sess-1", 1, "session.start", {"a": 1})
    storage.append_event("ev-2", "sess-1", 2, "terminal_output", {"chunk": 0})

    events = list(storage.pending_events())
    assert len(events) == 2
    assert events[0]["event_id"] == "ev-1"
    assert events[0]["sequence"] == 1


def test_mark_sent_removes(storage: Storage) -> None:
    storage.append_event("ev-1", "sess-1", 1, "session.start", {})
    storage.append_event("ev-2", "sess-1", 2, "terminal_output", {})
    storage.mark_events_sent(["ev-1"])

    remaining = list(storage.pending_events())
    assert len(remaining) == 1
    assert remaining[0]["event_id"] == "ev-2"
    assert storage.pending_event_count() == 1


def test_idempotent_append(storage: Storage) -> None:
    storage.append_event("ev-1", "sess-1", 1, "session.start", {"v": 1})
    storage.append_event("ev-1", "sess-1", 1, "session.start", {"v": 2})
    assert storage.pending_event_count() == 1


def test_session_roundtrip(storage: Storage) -> None:
    now = "2026-11-05T00:00:00+00:00"
    storage.save_session(
        {
            "session_id": "sess-1",
            "adapter": "hermes",
            "project_path": "C:/projects/x",
            "pid": 1234,
            "status": "running",
            "last_sequence": 42,
            "updated_at": now,
        }
    )
    sessions = storage.load_sessions()
    assert len(sessions) == 1
    assert sessions[0]["session_id"] == "sess-1"
    assert sessions[0]["pid"] == 1234
    assert sessions[0]["last_sequence"] == 42

    storage.delete_session("sess-1")
    assert storage.load_sessions() == []


def test_command_roundtrip(storage: Storage) -> None:
    storage.save_command("cmd-1", "sess-1", "executing")
    storage.save_command("cmd-1", "sess-1", "succeeded")
    storage.delete_command("cmd-1")
    assert storage.pending_event_count() == 0


def test_persistent_across_instances(tmp_path: Path) -> None:
    db = tmp_path / "bridge.db"
    s1 = Storage(db)
    s1.append_event("ev-1", "sess-1", 1, "session.start", {})
    s1.close()

    s2 = Storage(db)
    events = list(s2.pending_events())
    s2.close()
    assert len(events) == 1
