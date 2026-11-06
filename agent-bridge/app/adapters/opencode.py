"""Adapter OpenCode CLI (CLI_INTEGRATION §4).

OpenCode berjalan sebagai subprocess per instruksi:
    opencode run "<instruksi>" --format json [--session SID] [--dir PATH]

Beda dengan Hermes: event text ada di part.text (bukan root), dan status
dari step_finish.reason. Session ID OpenCode berformat ses_... dan diketahui
setelah instruksi pertama.

Approval: UnsupportedOperation (§5.3). serve (headless HTTP) TIDAK dipakai
karena aturan outbound-only (Aturan #7).
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
from collections.abc import AsyncIterator

from app.adapters.base import (
    AdapterCapabilities,
    BaseAdapter,
    OutputChunk,
    SessionStatus,
    UnsupportedOperation,
)

# Pemilihan binary (penting, jangan ditukar):
# - opencode-ai/bin/opencode.exe = v1.19.3 (didukung adapter ini)
# - @opencode/cli/bin/opencode.exe = v2.0.20 (API beda, suka hang >150 dtk)
# npm global "opencode" adalah shell wrapper ke opencode-ai; CreateProcess
# tidak bisa eksekusi wrapper jadi kita pakai .exe langsung.
_NPM = pathlib.Path.home() / "AppData/Roaming/npm/node_modules"
_OPENCODE_EXE = _NPM / "opencode-ai/bin/opencode.exe"
_OPENCODE_EXE_LEGACY = _NPM / "@opencode/cli/bin/opencode.exe"
OPENCODE_BINARY = (
    str(_OPENCODE_EXE)
    if _OPENCODE_EXE.exists()
    else str(_OPENCODE_EXE_LEGACY)
    if _OPENCODE_EXE_LEGACY.exists()
    else "opencode"
)


class OpenCodeAdapter(BaseAdapter):
    """Adapter untuk OpenCode CLI (subprocess per instruksi)."""

    name = "opencode"

    def __init__(self):
        self._session_id: str | None = None
        self._opencode_session_id: str | None = None
        self._status = SessionStatus.UNKNOWN
        self._pending: list[OutputChunk] = []

    async def validate_configuration(self) -> None:
        """Cek binary opencode bisa dieksekusi (exe langsung di Windows)."""
        if OPENCODE_BINARY == "opencode":
            if shutil.which("opencode") is None:
                raise FileNotFoundError("binary opencode tidak ditemukan di PATH")
            return
        if not pathlib.Path(OPENCODE_BINARY).exists():
            raise FileNotFoundError(f"binary {OPENCODE_BINARY} tidak ditemukan")

    async def detect_version(self) -> str:
        import asyncio

        proc = await asyncio.create_subprocess_exec(
            OPENCODE_BINARY, "--version",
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
        """Lazy: menunggu instruksi pertama (sama seperti Hermes)."""
        self._session_id = session_id
        self._status = SessionStatus.UNKNOWN

    def _clean_env(self) -> dict:
        """Buang PWD (gaya MSYS) yang disalahbaca opencode.exe sebagai cwd.

        Bash MSYS men-set PWD=/d/... sedangkan opencode native butuh path
        Windows; tanpa dibuang, gagal "Failed to change directory".
        """
        return {k: v for k, v in os.environ.items() if k != "PWD"}

    def _build_command(self, instruction: str) -> list[str]:
        cmd = [OPENCODE_BINARY, "run", instruction, "--format", "json"]
        if self._opencode_session_id:
            cmd.extend(["--session", self._opencode_session_id])
        return cmd

    async def write_input(self, text: str) -> None:
        """Jalankan satu instruksi: subprocess baru (output JSONL)."""
        import asyncio

        self._status = SessionStatus.RUNNING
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
        if proc.returncode is not None and self._status == SessionStatus.RUNNING:
            self._status = SessionStatus.FAILED

    def _parse_jsonl(self, text: str) -> None:
        """Parse baris JSON; status hanya dari event resmi (§5.3).

        OpenCode menaruh payload di field `part`: text ada di part.text,
        status selesai dari step_finish.reason.
        """
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            event_type = event.get("type")
            session_id = event.get("sessionID")
            if session_id:
                self._opencode_session_id = session_id
            part = event.get("part") or {}
            if event_type == "text":
                payload = part.get("text", "")
                if payload:
                    self._pending.append(
                        OutputChunk(
                            data=payload,
                            structured=True,
                            session_id=session_id,
                        )
                    )
            elif event_type == "step_finish":
                reason = part.get("reason")
                if reason == "stop":
                    self._status = SessionStatus.COMPLETED
                elif isinstance(reason, str) and reason != "stop":
                    # reason lain (tool_use, error, ...) -> selesai tapi bukan stop bersih
                    self._status = SessionStatus.FAILED

    async def send_approval(self, approval_request_id: str, approved: bool) -> None:
        raise UnsupportedOperation("opencode", "send_approval")

    async def interrupt(self) -> None:
        """Mode per-instruksi: interrupt adalah no-op."""
        return

    async def stop(self) -> None:
        self._status = SessionStatus.UNKNOWN

    async def get_status(self) -> str:
        return self._status

    async def collect_output(self) -> AsyncIterator[OutputChunk]:
        while self._pending:
            yield self._pending.pop(0)
