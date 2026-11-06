"""Terminal pipeline bridge (BRIDGE_DESIGN §5).

Tanggung jawab:
- ``decode(raw)``: UTF-8 dengan errors='replace' (U+FFFD).
- ``chunk(text)``: pecah output menjadi chunk <= 32 KiB (ADR-012).
- ``redact(text)``: ganti pola secret dengan REDACTED-<hash8> (ADR-010).
- ``Debouncer``: kumpulkan output selama window pendek (default 50 ms)
  sebelum di-chunk, untuk mengurangi event rate (backpressure).
- ``OutputBuffer``: buffer memori dibatasi (mis. 256 KiB per session);
  bila melampaui, buang chunk tertua dan catat output.truncated.

ANSI escape sequence dipertahankan apa adanya (ADR-009) - terminal virtual
klien yang bertugas merendernya.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
from collections.abc import Awaitable, Callable

# Batas (§16 Fase 2 + ADR-012)
CHUNK_LIMIT = 32 * 1024
BUFFER_LIMIT = 256 * 1024

# Pola secret untuk redaction (ADR-010). cloud API key, bearer token,
# password assignment dasar. Pola ini tidak ekstensif (ponytail: tambah
# tipe secret bila ditemukan pola bocor baru - pertahankan terbatas untuk
# menghindari false-positive yang merusak output CLI).
SECRET_PATTERNS: list[re.Pattern[str]] = [
    # AWS access key: AKIA + 16 alnum
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    # Sk-... style API keys (OpenAI/Anthropic/dll): sk- + 20+ word char
    re.compile(r"\b(sk-[A-Za-z0-9_\-]{20,})\b"),
    # Bearer token di header
    re.compile(r"(?i)(Bearer\s+)([A-Za-z0-9_\-\.=]{20,})"),
    # ghprs_/ghp_/github_pat_ token
    re.compile(r"\b((?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9]{20,})\b"),
    # password=<value>Assignment umum (CI env, URL query)
    re.compile(r"(?i)(password=)([^\s&'\"]+)"),
    # Private key header
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def decode(raw: bytes) -> str:
    """Decode UTF-8 dengan replacement character (tidak pernah raise)."""
    return raw.decode("utf-8", errors="replace")


def chunk(text: str, limit: int = CHUNK_LIMIT) -> list[str]:
    """Pecah text menjadi potongan <= limit byte (boundary karakter)."""
    if not text:
        return []
    encoded = text.encode("utf-8")
    if len(encoded) <= limit:
        return [text]

    parts: list[str] = []
    buf = b""
    for char in text:
        char_bytes = char.encode("utf-8")
        if len(buf) + len(char_bytes) > limit:
            parts.append(buf.decode("utf-8", errors="replace"))
            buf = b""
        buf += char_bytes
    if buf:
        parts.append(buf.decode("utf-8", errors="replace"))
    return parts


def redact(text: str) -> str:
    """Ganti pola secret dengan REDACTED-<hash8> (ADR-010).

    Hash 8 karakter dari secret asli supaya tetap konsisten per nilai
    (memudahkan korelasi tanpa membocorkan nilainya).
    """
    def _replace(match: re.Match[str]) -> str:
        secret = match.group(0)
        digest = hashlib.sha256(secret.encode()).hexdigest()[:8]
        return f"REDACTED-{digest}"

    result = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups:
            # Pola dengan prefix: hanya bagian secret yang diganti.
            def _replace_group(match: re.Match[str], _p: re.Pattern[str] = pattern) -> str:
                groups = match.groups()
                secret = groups[-1] if groups else match.group(0)
                digest = hashlib.sha256(secret.encode()).hexdigest()[:8]
                prefix = match.group(0)[: len(match.group(0)) - len(secret)]
                return f"{prefix}REDACTED-{digest}"

            result = pattern.sub(_replace_group, result)
        else:
            result = pattern.sub(_replace, result)
    return result


class Debouncer:
    """Kumpulkan output selama window pendek (default 50 ms) lalu flush.

    Mengurangi jumlah event terminal_output saat CLI memuntahkan output
    byte-demi-byte (backpressure ringan, §5).
    """

    def __init__(self, window_ms: int, on_flush: Callable[[str], Awaitable[None]]):
        self._window = window_ms / 1000.0
        self._on_flush = on_flush
        self._buffer = ""
        self._timer: asyncio.TimerHandle | None = None
        self._flushing = False
        self._loop: asyncio.AbstractEventLoop | None = None

    def feed(self, text: str) -> None:
        """Tambah output; jadwalkan flush setelah window."""
        self._buffer += text
        if self._loop is None:
            self._loop = asyncio.get_event_loop()
        if self._timer is not None and not self._timer.cancelled():
            # timer masih aktif (belum memancar) - output akan tergabung
            return
        self._timer = self._loop.call_later(self._window, self._schedule_flush)

    def _schedule_flush(self) -> None:
        asyncio.ensure_future(self.flush())

    async def flush(self) -> None:
        """Kirim output terkumpul ke callback."""
        if self._flushing or not self._buffer:
            return
        self._flushing = True
        payload, self._buffer = self._buffer, ""
        # timer sudah memancar (atau dibatalkan) - reset agar feed() berikut
        # bisa menjadwalkan window baru. Tanpa ini, feed() pasca-flush
        # mengira timer lama masih aktif dan output tidak pernah terkirim.
        self._timer = None
        try:
            await self._on_flush(payload)
        finally:
            self._flushing = False

    async def cancel(self) -> None:
        """Flush terakhir sebelum session berakhir."""
        if self._timer and not self._timer.cancelled():
            self._timer.cancel()
        await self.flush()


class OutputBuffer:
    """Buffer memori per session, bounded (default 256 KiB).

    Bila melampaui limit, chunk tertua dibuang dan dicatat via callback
    on_truncate (bridge mengirim event output.truncated, §5).
    """

    def __init__(
        self,
        limit: int = BUFFER_LIMIT,
        on_truncate: Callable[[int], Awaitable[None]] | None = None,
    ):
        self._limit = limit
        self._on_truncate = on_truncate
        self._chunks: list[tuple[float, str]] = []
        self._size = 0
        self._truncated = 0
        self._last_truncate_at = 0.0

    @property
    def size(self) -> int:
        return self._size

    @property
    def truncated(self) -> int:
        """Total byte yang dibuang sejak awal session."""
        return self._truncated

    def append(self, text: str) -> None:
        """Tambah chunk; buang chunk tertua bila melampaui limit."""
        now = time.monotonic()
        self._chunks.append((now, text))
        self._size += len(text.encode("utf-8"))
        self._evict()

    def _evict(self) -> None:
        """Buang chunk tertua sampai di bawah limit."""
        evicted = 0
        while self._size > self._limit and len(self._chunks) > 1:
            _, oldest = self._chunks.pop(0)
            evicted += len(oldest.encode("utf-8"))
            self._size -= evicted
        if evicted:
            self._truncated += evicted
            self._last_truncate_at = time.monotonic()

    def snapshot(self) -> str:
        """Gabungan seluruh chunk aktif (untuk tail/replay)."""
        return "".join(text for _, text in self._chunks)

    async def notify_truncation(self) -> None:
        """Panggil callback truncation bila ada perubahan."""
        if self._on_truncate and self._truncated and self._last_truncate_at:
            callback = self._on_truncate
            self._last_truncate_at = 0.0
            await callback(self._truncated)
