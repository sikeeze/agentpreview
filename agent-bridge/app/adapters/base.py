"""Adapter interface (CLI_INTEGRATION §2).

Setiap CLI dijalankan sebagai subprocess dengan PTY. Status hanya dari event
resmi CLI; bila tidak ada, status = unknown (§5.3: tidak menebak dari teks
output).

Fungsi yang tidak didukung mengembalikan UnsupportedOperation().
"""

from __future__ import annotations

import abc
from collections.abc import AsyncIterator
from dataclasses import dataclass


@dataclass(frozen=True)
class AdapterCapabilities:
    """Kapabilitas CLI (tipe: bool, default False)."""

    interactive_mode: bool = False
    headless_mode: bool = False
    structured_output: bool = False
    waiting_input_event: bool = False
    waiting_approval_event: bool = False
    approval_api: bool = False
    interrupt: bool = False
    resume_session: bool = False
    windows_support: bool = False


class SessionStatus:
    """Status sesi yang bisa dilaporkan adapter (§5.3)."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING_INPUT = "waiting_input"
    WAITING_APPROVAL = "waiting_approval"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class OutputChunk:
    """Satu potongan output + flag apakah ini event terstruktur."""

    data: str
    structured: bool = False
    session_id: str | None = None


class UnsupportedOperation(Exception):
    """CLI tidak mendukung operasi ini (bukan bug, batasan nyata)."""

    def __init__(self, adapter: str, operation: str):
        super().__init__(f"{adapter} tidak mendukung {operation}")
        self.adapter = adapter
        self.operation = operation


class BaseAdapter(abc.ABC):
    """Kontrak untuk semua adapter CLI."""

    name: str = "base"

    @abc.abstractmethod
    async def validate_configuration(self) -> None:
        """Cek binary/credential ada; raise bila tidak siap."""

    @abc.abstractmethod
    async def detect_version(self) -> str:
        """Versi CLI (string bebas)."""

    @abc.abstractmethod
    async def capabilities(self) -> AdapterCapabilities:
        """Deklarasi kapabilitas (tidak menjanjikan apa yang tidak ada)."""

    @abc.abstractmethod
    async def start(self, session_id: str, project_path: str) -> None:
        """Mulai sesi. Bisa lazy: tunggu instruksi pertama (Hermes/OpenCode)."""

    @abc.abstractmethod
    async def write_input(self, text: str) -> None:
        """Kirim instruksi/input ke CLI."""

    @abc.abstractmethod
    async def send_approval(self, approval_request_id: str, approved: bool) -> None:
        """Setujui/tolak permintaan approval."""

    @abc.abstractmethod
    async def interrupt(self) -> None:
        """Ctrl+C (SIGINT) ke process group CLI."""

    @abc.abstractmethod
    async def stop(self) -> None:
        """Hentikan sesi (SIGINT -> tunggu -> kill)."""

    @abc.abstractmethod
    async def get_status(self) -> str:
        """Status sesi (hanya dari event resmi CLI, §5.3)."""

    @abc.abstractmethod
    def collect_output(self) -> AsyncIterator[OutputChunk]:
        """Stream output terstruktur (JSONL yang sudah diparse)."""
