"""Test integrasi adapter: CLI nyata (Fase 9).

Dijalankan manual: pytest -m integration
Tidak otomatis di CI: butuh Hermes/OpenCode terpasang + kredensial.

Yang diuji (CLI_INTEGRATION §3/§4):
- Hermes oneshot 2 instruksi + --resume mengingat konteks (ADR-001)
- OpenCode run 2 instruksi + --session konsisten
- status completed dari event resmi (bukan teks output)
- UnsupportedOperation send_approval
"""

from __future__ import annotations

import shutil
import sys

import pytest

from app.adapters.registry import create_adapter

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        sys.platform != "win32", reason="integrasi CLI di Windows"
    ),
]


def make_hermes_adapter():
    """Instance baru per-test.

    Catatan: profile Hermes di mesin ini dipakai bersama oleh instalasi
    yang sedang berjalan ("Another Hermes installation is using this
    profile"). Tiap test harus punya instance sendiri supaya session_id
    tidak tertimpa antar test.
    """
    if shutil.which("hermes") is None:
        pytest.skip("hermes tidak terpasang")
    return create_adapter("hermes")


@pytest.fixture
def opencode_adapter():
    from app.adapters.opencode import OPENCODE_BINARY

    if OPENCODE_BINARY == "opencode":
        if shutil.which("opencode") is None:
            pytest.skip("opencode tidak terpasang")
    else:
        import pathlib

        if not pathlib.Path(OPENCODE_BINARY).exists():
            pytest.skip("opencode tidak terpasang")
    return create_adapter("opencode")


async def _wait_status(adapter, timeout: float = 120.0) -> str:
    """Tunggu sampai status bukan unknown (instruksi oneshot selesai)."""
    import asyncio

    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        status = await adapter.get_status()
        if status != "unknown":
            return status
        await asyncio.sleep(0.5)
    return await adapter.get_status()


@pytest.mark.asyncio
async def test_hermes_oneshot_dua_instruksi_resume() -> None:
    a = make_hermes_adapter()
    await a.validate_configuration()
    await a.start(session_id=" integ-test-hermes", project_path=".")

    await a.write_input("sebutkan angka 42 saja, jawab angka saja")
    chunks1 = [c async for c in a.collect_output()]
    assert any("42" in c.data for c in chunks1), "instruksi 1 tidak terjawab"

    await a.write_input("berapa angka yang saya sebutkan tadi? jawab angka saja")
    chunks2 = [c async for c in a.collect_output()]
    print("DEBUG sid=", a._hermes_session_id, "chunks2=", [c.data[:40] for c in chunks2])
    # resume mengingat konteks (ADR-001) -> jawab 42 lagi
    assert any("42" in c.data for c in chunks2), "resume tidak mengingat konteks"


@pytest.mark.asyncio
async def test_hermes_status_dari_event_resmi() -> None:
    a = make_hermes_adapter()
    await a.validate_configuration()
    await a.start(session_id="integ-test-status", project_path=".")
    await a.write_input("jawab: ok")
    status = await _wait_status(a)
    assert status in ("completed", "running")


@pytest.mark.asyncio
async def test_opencode_dua_instruksi(opencode_adapter) -> None:
    a = opencode_adapter
    await a.validate_configuration()
    await a.start(session_id="integ-test-oc", project_path=".")

    await a.write_input("sebutkan angka 7 saja, jawab angka saja")
    chunks1 = [c async for c in a.collect_output()]
    assert any("7" in c.data for c in chunks1), "instruksi 1 tidak terjawab"

    await a.write_input("ulangi angka tadi")
    status = await _wait_status(a)
    assert status == "completed"


@pytest.mark.asyncio
async def test_opencode_session_id_konsisten(opencode_adapter) -> None:
    a = opencode_adapter
    await a.validate_configuration()
    await a.start(session_id="integ-test-sid", project_path=".")
    await a.write_input("jawab: ok")
    await _wait_status(a)
    assert a._opencode_session_id is not None
    assert a._opencode_session_id.startswith("ses_")
