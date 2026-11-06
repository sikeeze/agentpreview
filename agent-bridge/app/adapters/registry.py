"""Registry adapter: nama CLI -> kelas adapter (Fase 9).

Bridge memilih adapter dari agent_type device. Adapter yang belum
terverifikasi (claude_code, codex) tetap ada di registry tapi
validasi konfigurasi akan menolak saat binary belum siap.
"""

from __future__ import annotations

from app.adapters.base import (
    AdapterCapabilities,
    BaseAdapter,
    OutputChunk,
    SessionStatus,
    UnsupportedOperation,
)
from app.adapters.hermes import HermesAdapter
from app.adapters.opencode import OpenCodeAdapter

_REGISTRY: dict[str, type[BaseAdapter]] = {
    "hermes": HermesAdapter,
    "opencode": OpenCodeAdapter,
}


def get_adapter_names() -> list[str]:
    """Daftar adapter yang terdaftar."""
    return sorted(_REGISTRY.keys())


def create_adapter(agent_type: str) -> BaseAdapter:
    """Buat instance adapter; raise ValueError bila agent_type tidak dikenal."""
    adapter_class = _REGISTRY.get(agent_type)
    if adapter_class is None:
        raise ValueError(f"agent_type tidak dikenal: {agent_type}")
    return adapter_class()
