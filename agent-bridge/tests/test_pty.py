"""Test PTY process manager (BRIDGE_DESIGN §4).

Integration test: spawn `python -q` interaktif, ketik ekspresi, baca
output lewat ANSI-capable PTY. Skip otomatis di non-Windows.
"""

from __future__ import annotations

import asyncio
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32", reason="winpty hanya tersedia di Windows"
)

from app.process_manager.pty import PtyProcess  # noqa: E402 - setelah skipif check


async def wait_for(predicate, timeout: float = 15.0, interval: float = 0.1):  # type: ignore[no-untyped-def]
    """Polling hingga predicate True atau timeout (test tidak flaky)."""
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        if predicate():
            return True
        await asyncio.sleep(interval)
    return predicate()


@pytest.mark.asyncio
async def test_spawn_dan_baca_output_repl(tmp_path) -> None:  # type: ignore[no-untyped-def]
    output: list[str] = []

    async def on_output(data: bytes) -> None:
        output.append(data.decode("utf-8", errors="replace"))

    pty = PtyProcess(
        command=[sys.executable, "-q", "-i"],
        cwd=tmp_path,
        cols=120,
        rows=40,
        on_output=on_output,
    )

    pid = await pty.start()
    assert pid > 0
    assert pty.is_running

    try:
        # tunggu REPL siap (banner muncul)
        await wait_for(lambda: ">>>" in "".join(output) or len(output) > 2)
        await pty.write("print('HELLO_FROM_PTY')\r")
        assert await wait_for(lambda: "HELLO_FROM_PTY" in "".join(output)), (
            "output REPL tidak terbaca"
        )
    finally:
        await pty.stop()

    assert not pty.is_running


@pytest.mark.asyncio
async def test_exit_code_tercatat(tmp_path) -> None:  # type: ignore[no-untyped-def]
    pty = PtyProcess(
        command=[sys.executable, "-c", "import sys; sys.exit(7)"],
        cwd=tmp_path,
    )

    await pty.start()
    assert await wait_for(lambda: not pty.is_running), "process tidak keluar"
    assert pty.exit_code == 7


@pytest.mark.asyncio
async def test_write_input_ke_stdin(tmp_path) -> None:  # type: ignore[no-untyped-def]
    output: list[str] = []

    async def on_output(data: bytes) -> None:
        output.append(data.decode("utf-8", errors="replace"))

    # `type` command membaca stdin dan meng-echo-nya
    pty = PtyProcess(
        command=["cmd", "/c", "type", "CON"],
        cwd=tmp_path,
        on_output=on_output,
    )

    await pty.start()
    try:
        await wait_for(lambda: len(output) > 0)
        await pty.write("MARKER_INPUT_TEST\r")
        assert await wait_for(lambda: "MARKER_INPUT_TEST" in "".join(output))
    finally:
        await pty.stop()


@pytest.mark.asyncio
async def test_resize_pty(tmp_path) -> None:  # type: ignore[no-untyped-def]
    pty = PtyProcess(
        command=[sys.executable, "-q", "-i"],
        cwd=tmp_path,
    )
    await pty.start()
    try:
        await pty.resize(rows=50, cols=200)
    finally:
        await pty.stop()


@pytest.mark.asyncio
async def test_spawn_gagal_melempar_adapter_error(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.core.exceptions import AdapterError

    pty = PtyProcess(
        command=["binary-tidak-ada-12345"],
        cwd=tmp_path,
    )
    with pytest.raises(AdapterError):
        await pty.start()
