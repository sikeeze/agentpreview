"""Adapter Hermes Agent (CLI_INTEGRATION §3).

Hermes berjalan sebagai subprocess oneshot per instruksi:
    hermes chat -q "<instruksi>" --oneshot --format stream-json [--resume SID]

Session lifecycle: session dimulai saat instruksi pertama tiba (lazy start).
Resume via --resume <session_id> terverifikasi mengingat konteks (ADR-001).

Status hanya dari event resmi:
- subprocess jalan + belum result -> running
- result.exit_code == 0 -> completed
- result.exit_code != 0 -> failed
- tidak bisa menentukan -> unknown

Approval: UnsupportedOperation (tidak ada event resmi, §5.3).
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import AsyncIterator

from app.adapters.base import (
    AdapterCapabilities,
    BaseAdapter,
    OutputChunk,
    SessionStatus,
    UnsupportedOperation,
)

HERMES_BINARY = "hermes"


class HermesAdapter(BaseAdapter):
    """Adapter untuk Hermes Agent CLI (subprocess oneshot per instruksi)."""

    name = "hermes"

    def __init__(self):
        self._session_id: str | None = None
        self._hermes_session_id: str | None = None
        self._current_output: list[dict] = []
        self._status = SessionStatus.UNKNOWN
        self._pending: list[OutputChunk] = []

    async def validate_configuration(self) -> None:
        """Cek binary hermes ada di PATH."""
        if shutil.which(HERMES_BINARY) is None:
            raise FileNotFoundError(f"binary {HERMES_BINARY} tidak ditemukan di PATH")

    async def detect_version(self) -> str:
        """Versi Hermes (hanya untuk dipaparkan, bukan untuk logika)."""
        import asyncio

        proc = await asyncio.create_subprocess_exec(
            "hermes", "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        return stdout.decode("utf-8", errors="replace").strip()

    async def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            interactive_mode=False,
            headless_mode=True,
            structured_output=True,
            waiting_input_event=False,
            waiting_approval_event=False,
            approval_api=False,
            interrupt=True,
            resume_session=True,
            windows_support=True,
        )

    async def start(self, session_id: str, project_path: str) -> None:
        """Catat session_id; Hermes lazy (instruksi pertama yang memulai)."""
        self._session_id = session_id
        self._status = SessionStatus.UNKNOWN
        self._current_output = []

    def _clean_env(self) -> dict:
        """Buang variabel pengujian dari env subprocess.

        Kejadian nyata: PYTEST_* / CI membuat Hermes menjalankan subprocess
        dengan profil terpisah, sehingga --resume <sid> tidak mengembalikan
        riwayat. Bersihkan agar subprocess CLI berperilaku seperti CLI biasa.
        """
        return {
            k: v
            for k, v in os.environ.items()
            if not k.startswith("PYTEST_") and not k.startswith("COV_") and k != "CI"
        }

    def _build_command(self, instruction: str) -> list[str]:
        """Bangun command oneshot (dengan --resume bila sudah ada session)."""
        cmd = [
            "hermes", "chat", "-q", instruction,
            "--oneshot", "--format", "stream-json",
        ]
        if self._hermes_session_id:
            cmd.extend(["--resume", self._hermes_session_id])
        return cmd

    async def write_input(self, text: str) -> None:
        """Jalankan satu instruksi: subprocess oneshot baru.

        Per instruksi = subprocess baru (startup overhead ~1-3 dtk,
        catat di PERFORMANCE.md Fase 17). Output dikumpulkan untuk
        collect_output().
        """
        import asyncio

        self._status = SessionStatus.RUNNING
        self._current_output = []
        cmd = self._build_command(text)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self._clean_env(),
        )
        try:
            stdout, stderr = await proc.communicate()
        except asyncio.CancelledError:
            proc.kill()
            raise
        self._parse_jsonl(stdout.decode("utf-8", errors="replace"))
        # Baris terakhir non-JSON kadang berisi "session_id: ..."
        if self._hermes_session_id is None:
            self._hermes_session_id = self._extract_session_id_from_text(
                stdout.decode("utf-8", errors="replace")
            )
        if proc.returncode is not None and self._status == SessionStatus.RUNNING:
            # subprocess sudah selesai tapi tidak ada event result -> unknown
            self._status = SessionStatus.UNKNOWN

    def _parse_jsonl(self, text: str) -> None:
        """Parse setiap baris JSON; hanya tipe event resmi yang mempengaruhi status."""
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            event_type = event.get("type")
            if event_type == "system" and event.get("subtype") == "init":
                sid = event.get("session_id")
                if sid:
                    self._hermes_session_id = sid
            elif event_type == "text":
                payload = event.get("text", "")
                if payload:
                    self._current_output.append(event)
                    self._pending.append(
                        OutputChunk(data=payload, structured=True, session_id=self._hermes_session_id)
                    )
            elif event_type == "result":
                exit_code = event.get("exit_code")
                sid = event.get("session_id")
                if sid:
                    self._hermes_session_id = sid
                if exit_code == 0:
                    self._status = SessionStatus.COMPLETED
                elif isinstance(exit_code, int):
                    self._status = SessionStatus.FAILED
                else:
                    self._status = SessionStatus.UNKNOWN

    def _extract_session_id_from_text(self, text: str) -> str | None:
        """Fallback: baris 'session_id: <id>' di akhir output."""
        for line in text.splitlines():
            if line.startswith("session_id:"):
                return line.split(":", 1)[1].strip() or None
        return None

    async def send_approval(self, approval_request_id: str, approved: bool) -> None:
        """Hermes tidak punya event approval resmi (§5.3)."""
        raise UnsupportedOperation("hermes", "send_approval")

    async def interrupt(self) -> None:
        """Tidak ada subprocess persistent di mode oneshot; no-op aman."""
        # subprocess oneshot sudah komunikasi() secara blocking; interrupt
        # adalah no-op pada arsitektur ini (perf: tidak ada loop baca async).
        return

    async def stop(self) -> None:
        """Hentikan sesi. Mode oneshot: subprocess sudah selesai per instruksi."""
        self._status = SessionStatus.UNKNOWN

    async def get_status(self) -> str:
        return self._status

    async def collect_output(self) -> AsyncIterator[OutputChunk]:
        """Ambil chunk terstruktur yang sudah terkumpul (dipanggil setelah write_input)."""
        while self._pending:
            yield self._pending.pop(0)
