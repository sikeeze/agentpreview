"""Test adapter (Fase 9, CLI_INTEGRATION §2/§3/§4).

Test unit: interface, capabilities, UnsupportedOperation, parsing JSONL.
Test integrasi (CLI nyata) pakai marker @pytest.mark.integration
 agar tidak jalan otomatis di CI tanpa CLI terpasang.
"""

from __future__ import annotations

import pytest

from app.adapters.base import (
    AdapterCapabilities,
    OutputChunk,
    SessionStatus,
    UnsupportedOperation,
)
from app.adapters.hermes import HermesAdapter
from app.adapters.opencode import OpenCodeAdapter
from app.adapters.registry import create_adapter, get_adapter_names


def test_registry_berisi_hermes_dan_opencode() -> None:
    names = get_adapter_names()
    assert "hermes" in names
    assert "opencode" in names


def test_registry_agent_type_tidak_dikenal() -> None:
    with pytest.raises(ValueError):
        create_adapter("tidak-ada")


@pytest.mark.asyncio
async def test_capabilities_hermes_sesuai_matriks() -> None:
    caps = await HermesAdapter().capabilities()
    assert caps.structured_output is True
    assert caps.headless_mode is True
    assert caps.resume_session is True
    assert caps.approval_api is False
    assert caps.waiting_approval_event is False


@pytest.mark.asyncio
async def test_capabilities_opencode_sesuai_matriks() -> None:
    caps = await OpenCodeAdapter().capabilities()
    assert caps.structured_output is True
    assert caps.resume_session is True
    assert caps.approval_api is False


@pytest.mark.asyncio
async def test_send_approval_hermes_unsupported() -> None:
    a = HermesAdapter()
    with pytest.raises(UnsupportedOperation) as exc_info:
        await a.send_approval("req-1", True)
    assert "hermes" in str(exc_info.value)


@pytest.mark.asyncio
async def test_send_approval_opencode_unsupported() -> None:
    a = OpenCodeAdapter()
    with pytest.raises(UnsupportedOperation):
        await a.send_approval("req-1", False)


@pytest.mark.asyncio
async def test_hermes_parse_jsonl_session_id_dari_init_dan_result() -> None:
    a = HermesAdapter()
    a._parse_jsonl(
        '{"type": "system", "subtype": "init", "session_id": "S1"}\n'
        '{"type": "result", "session_id": "S2", "exit_code": 0}\n'
    )
    assert a._hermes_session_id == "S2"
    assert await a.get_status() == SessionStatus.COMPLETED


@pytest.mark.asyncio
async def test_hermes_parse_status_dari_exit_code() -> None:
    a = HermesAdapter()
    a._parse_jsonl('{"type": "result", "session_id": "S", "exit_code": 0}\n')
    assert await a.get_status() == SessionStatus.COMPLETED
    a2 = HermesAdapter()
    a2._parse_jsonl('{"type": "result", "session_id": "S", "exit_code": 3}\n')
    assert await a2.get_status() == SessionStatus.FAILED


@pytest.mark.asyncio
async def test_hermes_parse_abai_baris_non_json() -> None:
    a = HermesAdapter()
    a._parse_jsonl("bukan json\n")
    assert await a.get_status() == SessionStatus.UNKNOWN


@pytest.mark.asyncio
async def test_opencode_parse_text_di_part() -> None:
    a = OpenCodeAdapter()
    a._parse_jsonl(
        '{"type":"text","sessionID":"ses_1","part":{"type":"text","text":"7"}}\n'
    )
    assert await a.get_status() == SessionStatus.UNKNOWN


@pytest.mark.asyncio
async def test_opencode_parse_step_finish_stop() -> None:
    a = OpenCodeAdapter()
    a._parse_jsonl(
        '{"type":"step_finish","sessionID":"ses_1","part":{"reason":"stop"}}\n'
    )
    assert await a.get_status() == SessionStatus.COMPLETED


@pytest.mark.asyncio
async def test_opencode_session_id_dari_event() -> None:
    a = OpenCodeAdapter()
    a._parse_jsonl(
        '{"type":"step_start","sessionID":"ses_X","part":{"type":"step-start"}}\n'
    )
    assert a._opencode_session_id == "ses_X"


def test_opencode_build_command_dengan_session() -> None:
    a = OpenCodeAdapter()
    a._opencode_session_id = "ses_X"
    cmd = a._build_command("halo")
    assert "--session" in cmd and "ses_X" in cmd


def test_hermes_build_command_dengan_resume() -> None:
    a = HermesAdapter()
    a._hermes_session_id = "20261106_224227_8747d2"
    cmd = a._build_command("halo")
    assert "--resume" in cmd and "20261106_224227_8747d2" in cmd


def test_output_chunk_default() -> None:
    c = OutputChunk(data="x")
    assert c.structured is False
    assert c.session_id is None


def test_capabilities_dataclass_default_false() -> None:
    caps = AdapterCapabilities()
    assert caps.approval_api is False
    assert caps.interrupt is False
