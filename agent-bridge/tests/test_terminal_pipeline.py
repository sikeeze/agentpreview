"""Test terminal pipeline (BRIDGE_DESIGN §5)."""

from __future__ import annotations

import asyncio

import pytest

from app.terminal.pipeline import (
    BUFFER_LIMIT,
    CHUNK_LIMIT,
    Debouncer,
    OutputBuffer,
    chunk,
    decode,
    redact,
)


def test_decode_replace() -> None:
    # byte invalid UTF-8 -> U+FFFD (satu per byte invalid), tidak raise
    assert decode(b"\xff\xfe") == "��"
    assert decode(b"a\xff") == "a�"


def test_decode_ascii() -> None:
    assert decode(b"hello") == "hello"


def test_konstanta_batas_sesuai_adr() -> None:
    assert CHUNK_LIMIT == 32 * 1024
    assert BUFFER_LIMIT == 256 * 1024


def test_chunk_empty() -> None:
    assert chunk("") == []


def test_chunk_short() -> None:
    assert chunk("hello") == ["hello"]


def test_chunk_boundary_karakter() -> None:
    # tidak boleh memotong di tengah codepoint multi-byte
    text = "你" * 100
    parts = chunk(text, limit=6)  # 3 byte per char, limit 6 byte = 2 char
    assert all(len(p.encode("utf-8")) <= 6 for p in parts)
    assert "".join(parts) == text


def test_chunk_limit_default() -> None:
    text = "x" * (CHUNK_LIMIT + 100)
    parts = chunk(text)
    assert all(len(p.encode("utf-8")) <= CHUNK_LIMIT for p in parts)
    assert "".join(parts) == text


def test_redact_aws_key() -> None:
    text = "aws key AKIAIOSFODNN7EXAMPLE leaked"
    result = redact(text)
    assert "AKIAIOSFODNN7EXAMPLE" not in result
    assert "REDACTED-" in result


def test_redact_sk_key() -> None:
    text = "openai-key: sk-abc123def456ghi789jkl012mno345pqr"
    result = redact(text)
    assert "sk-abc123" not in result
    assert "REDACTED-" in result


def test_redact_bearer_prefix_dipertahankan() -> None:
    text = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.tztZ"
    result = redact(text)
    assert result.startswith("Authorization: Bearer REDACTED-")


def test_redact_github_token() -> None:
    text = "token ghp_A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
    result = redact(text)
    assert "ghp_" not in result


def test_redact_password_assignment() -> None:
    text = "curl -u user:pass https://x.com/?password=s3cr3t123"
    result = redact(text)
    assert "s3cr3t123" not in result


def test_redact_private_key_block() -> None:
    text = "-----BEGIN RSA PRIVATE KEY-----\nMIIEow==\n-----END RSA PRIVATE KEY-----"
    result = redact(text)
    assert "REDACTED-" in result


def test_redact_ansi_tidak_terganggu() -> None:
    # ANSI escape dipertahankan apa adanya (ADR-009)
    text = "\x1b[32mgreen\x1b[0m text"
    assert redact(text) == text


def test_redact_konsisten_per_nilai() -> None:
    # secret yang sama -> hash yang sama
    text1 = "key AKIAIOSFODNN7EXAMPLE here"
    text2 = "another AKIAIOSFODNN7EXAMPLE mention"
    r1 = redact(text1)
    r2 = redact(text2)
    hash1 = r1.split("REDACTED-")[1].split()[0]
    hash2 = r2.split("REDACTED-")[1].split()[0]
    assert hash1 == hash2


@pytest.mark.asyncio
async def test_debouncer_merge_output() -> None:
    flushed: list[str] = []
    debouncer = Debouncer(window_ms=50, on_flush=lambda t: _append(flushed, t))

    debouncer.feed("hello ")
    debouncer.feed("world")
    await asyncio.sleep(0.15)
    assert flushed == ["hello world"]


@pytest.mark.asyncio
async def test_debouncer_feed_lanjut_setelah_flush() -> None:
    """Bug regressions: feed() setelah flush pertama harus tetap terkirim.

    Awalnya feed() melihat timer lama belum dibatalkan sehingga output
    setelah flush pertama tidak pernah dikirim (hanya 1 event).
    """
    flushed: list[str] = []
    debouncer = Debouncer(window_ms=50, on_flush=lambda t: _append(flushed, t))

    debouncer.feed("batch-1")
    await asyncio.sleep(0.15)  # flush pertama
    assert flushed == ["batch-1"]

    debouncer.feed("batch-2a")
    debouncer.feed("batch-2b")
    await asyncio.sleep(0.15)
    assert flushed == ["batch-1", "batch-2abatch-2b"], flushed


@pytest.mark.asyncio
async def test_debouncer_cancel_flushes_pending() -> None:
    flushed: list[str] = []
    debouncer = Debouncer(window_ms=5000, on_flush=lambda t: _append(flushed, t))

    debouncer.feed("pending")
    await debouncer.cancel()
    assert flushed == ["pending"]


async def _append(store: list[str], text: str) -> None:
    store.append(text)


@pytest.mark.asyncio
async def test_output_buffer_bounded() -> None:
    truncated: list[int] = []
    buf = OutputBuffer(limit=100, on_truncate=lambda n: _append_int(truncated, n))

    buf.append("a" * 60)
    buf.append("b" * 60)  # total 120 > 100 -> evict chunk tertua
    assert buf.size <= 100
    assert buf.truncated >= 20
    assert "b" in buf.snapshot()

    await buf.notify_truncation()
    assert truncated  # callback terpanggil


async def _append_int(store: list[int], value: int) -> None:
    store.append(value)


@pytest.mark.asyncio
async def test_output_buffer_snapshot() -> None:
    buf = OutputBuffer(limit=1000)
    buf.append("one")
    buf.append("two")
    assert buf.snapshot() == "onetwo"
