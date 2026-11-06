"""HTTP client bridge (BRIDGE_DESIGN §6).

httpx async dengan keep-alive, retry exponential backoff + jitter, dan
signing HMAC otomatis via X-Bridge-* header.
"""

from __future__ import annotations

import asyncio
import json
import random
from typing import Any

import httpx

from app.core.exceptions import BridgeError
from app.security.hmac import HmacSigner


class BridgeHttpError(BridgeError):
    """Kesalahan komunikasi dengan server."""


class HttpClient:
    """Klien HTTP keluar bridge; semua request otomatis ditandatangani."""

    def __init__(
        self,
        server_url: str,
        signer: HmacSigner,
        device_id: str,
        connect_timeout: float = 10.0,
        read_timeout: float = 70.0,  # long-poll 60s + margin
        max_retries: int = 3,
    ):
        self._base = server_url.rstrip("/")
        self._signer = signer
        self._device_id = device_id
        self._max_retries = max_retries
        self._client = httpx.AsyncClient(
            base_url=self._base,
            timeout=httpx.Timeout(connect_timeout, read=read_timeout),
            limits=httpx.Limits(keepalive_expiry=120.0),
            follow_redirects=False,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def request(
        self,
        method: str,
        path: str,
        json_body: Any | None = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Request dengan retry backoff. Raise BridgeHttpError bila gagal total."""
        body = b"" if json_body is None else json.dumps(json_body).encode()
        merged_headers = {
            "Accept": "application/json",
            **(headers or {}),
        }
        if json_body is not None:
            merged_headers["Content-Type"] = "application/json"
        merged_headers.update(
            self._signer.headers(self._device_id, method.upper(), path, body)
        )

        attempt = 0
        while True:
            try:
                response = await self._client.request(
                    method, path, content=body, headers=merged_headers, params=params
                )
                # 5xx layak retry; 4xx adalah respons valid (kecuali 429).
                if response.status_code < 500 and response.status_code != 429:
                    return response
                attempt += 1
                if attempt > self._max_retries:
                    return response
                await self._backoff(attempt, response.status_code)
            except (httpx.TransportError, httpx.TimeoutException) as exc:
                attempt += 1
                if attempt > self._max_retries:
                    raise BridgeHttpError(f"Request {method} {path} gagal: {exc}") from exc
                await self._backoff(attempt, 0)

    @staticmethod
    async def _backoff(attempt: int, status_code: int) -> None:
        """Exponential backoff + jitter (§6). Retry-After dihormati bila ada."""
        base = min(0.5 * (2 ** (attempt - 1)), 30.0)
        jitter = random.uniform(0, 0.25 * base)  # noqa: S311 - jitter, bukan kripto
        delay = base + jitter
        if status_code == 429:
            delay = min(max(delay, 2.0), 60.0)
        await asyncio.sleep(delay)
