"""Process manager bridge (BRIDGE_DESIGN §4).

Spawn subprocess CLI di PTY Windows (ConPTY via winpty.PtyProcess), baca
output di thread dedicated (API winpty sinkron), kirim ke terminal pipeline.

Pembacaan dilakukan via asyncio.to_thread agar event loop bridge tidak
terblokir. kill() memakai PtyProcess.kill(sig); di Windows signal di-mock
oleh winpty (hanya "kill" yang efektif), jadi gunakan terminate(force=True)
sebagai fallback bila kill tidak menghentikan process.
"""

from __future__ import annotations

import asyncio
import signal
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.core.exceptions import AdapterError
from app.core.logging import LoggerBridge

INTERRUPT_WAIT_SECONDS = 3.0
READ_CHUNK_SIZE = 4096

# Sentinel: winpty mengembalikan string kosong saat buffer sementara kosong
# (bukan EOF). Loopreader membedakannya dari EOF sebenarnya via nilai ini.
NO_DATA = b"__no_data__"


class PtyProcess:
    """Wrapper asyncio-friendly di atas winpty.PtyProcess."""

    def __init__(
        self,
        command: list[str],
        cwd: Path,
        cols: int = 120,
        rows: int = 40,
        logger: LoggerBridge | None = None,
        on_output: Callable[[bytes], Awaitable[None]] | None = None,
    ):
        self._command = command
        self._cwd = cwd
        self._cols = cols
        self._rows = rows
        self._logger = logger
        self._on_output = on_output
        self._pty: object | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._alive = False
        self._exit_code: int | None = None

    @property
    def pid(self) -> int | None:
        return getattr(self._pty, "pid", None)

    @property
    def is_running(self) -> bool:
        return self._alive

    @property
    def exit_code(self) -> int | None:
        return self._exit_code

    async def start(self) -> int:
        """Spawn process di PTY. Kembalikan pid."""
        import winpty

        try:
            pty = await asyncio.to_thread(
                winpty.PtyProcess.spawn,
                self._command,
                cwd=str(self._cwd),
                dimensions=(self._rows, self._cols),
            )
        except Exception as exc:
            raise AdapterError(f"Spawn PTY gagal: {exc}") from exc

        self._pty = pty
        self._alive = True
        self._reader_task = asyncio.create_task(self._read_loop(), name="pty-reader")
        pid = self.pid
        if pid is None:
            raise AdapterError("Spawn PTY tidak mengembalikan pid")
        return pid

    async def _read_loop(self) -> None:
        """Baca output PTY di thread, kirim ke callback."""
        try:
            while self._alive:
                data = await asyncio.to_thread(self._read_once)
                if data == NO_DATA:
                    await asyncio.sleep(0.05)
                    continue
                if not data:
                    self._alive = False
                    break
                if self._on_output:
                    await self._on_output(data)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - reader crash tidak boleh membunuh bridge
            if self._logger:
                self._logger.error("PTY reader error", extra={"exc": str(exc)})
        finally:
            self._alive = False
            self._exit_code = await self._collect_exit_code()

    def _read_once(self) -> bytes:
        """Baca chunk output; kembalikan None-sentinel saat tidak ada data
        (non-blocking) dan b'' hanya saat EOF/close.

        winpty mengembalikan string kosong saat buffer sementara kosong
        (bukan EOF) dan EOFError saat process sudah keluar - kedua kasus
        harus dibedakan agar reader tidak berhenti sebelum waktunya.
        """
        if self._pty is None:
            return b""
        try:
            data = self._pty.read(READ_CHUNK_SIZE)
        except EOFError:
            return b""  # process keluar -> EOF sebenarnya
        except (OSError, ValueError):
            return b""
        if not data:
            return NO_DATA  # buffer kosong, bukan EOF
        if isinstance(data, str):
            data = data.encode("utf-8", errors="replace")
        return data if isinstance(data, bytes) else b""

    async def _collect_exit_code(self) -> int | None:
        """Baca exit code via property `exitstatus` (bukan method).

        winpty hanya mengisi property setelah process benar-benar keluar;
        bila masih hidup, kembalikan None.
        """
        if self._pty is None:
            return None
        try:
            if await asyncio.to_thread(self._pty.isalive):
                return None
            code = await asyncio.to_thread(lambda: self._pty.exitstatus)
            return int(code) if code is not None else None
        except Exception:  # noqa: BLE001
            return None

    async def write(self, data: str) -> None:
        """Kirim input ke PTY (diketik ke stdin CLI)."""
        if self._pty is None:
            raise AdapterError("PTY belum di-spawn")
        await asyncio.to_thread(self._pty.write, data)

    async def resize(self, rows: int, cols: int) -> None:
        if self._pty is None:
            raise AdapterError("PTY belum di-spawn")
        await asyncio.to_thread(self._pty.setwinsize, rows, cols)

    async def interrupt(self) -> None:
        """Kirim Ctrl+C (BRIDGE_DESIGN §4). Tunggu 3 detik; kill bila masih hidup."""
        if self._pty is None or not self._alive:
            return
        if self._logger:
            self._logger.info("Mengirim interrupt (Ctrl+C) ke PTY")
        try:
            await asyncio.to_thread(self._pty.sendintr)
        except Exception as exc:  # noqa: BLE001
            if self._logger:
                self._logger.warning("Gagal kirim Ctrl+C", extra={"exc": str(exc)})

        try:
            await asyncio.wait_for(self._wait_exit(), timeout=INTERRUPT_WAIT_SECONDS)
            return
        except asyncio.TimeoutError:
            pass
        await self.kill()

    async def _wait_exit(self) -> None:
        while self._alive:
            await asyncio.sleep(0.05)

    async def kill(self) -> None:
        """Kill process (SIGKILL equivalence di Windows)."""
        if self._pty is None or not self._alive:
            return
        if self._logger:
            self._logger.info("Kill process PTY", extra={"pid": self.pid})
        try:
            self._alive = False
            await asyncio.to_thread(self._pty.kill, signal.SIGKILL)
        except Exception:  # noqa: BLE001
            try:
                await asyncio.to_thread(self._pty.terminate, True)
            except Exception as exc:  # noqa: BLE001
                if self._logger:
                    self._logger.warning("Kill gagal", extra={"exc": str(exc)})
        finally:
            self._exit_code = await self._collect_exit_code()

    async def stop(self) -> None:
        """Berhenti: kill bila masih hidup, tunggu reader selesai.

        Reader dibungkus wait_for (5 detik) karena asyncio.to_thread tidak
        bisa dibatalkan di tengah jalan - bila thread winpty terblokir,
        bridge tetap harus bisa shutdown (ADR-013 graceful shutdown).
        """
        if self._alive:
            await self.kill()
        if self._reader_task:
            self._reader_task.cancel()
            try:
                await asyncio.wait_for(self._reader_task, timeout=5.0)
            except (asyncio.CancelledError, asyncio.TimeoutError, Exception):
                pass
