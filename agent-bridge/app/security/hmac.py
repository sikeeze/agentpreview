"""HMAC signing bridge (BRIDGE_DESIGN §9, openapi.yaml bridgeHmac).

Kunci = sha256(device token plain), sama dengan yang disimpan server di
device_tokens.token_hash. Canonical request (newline-separated):

    METHOD \n PATH \n TIMESTAMP \n NONCE \n BODY_SHA256_HEX
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time


class HmacSigner:
    """Tanda tangani request dengan HMAC-SHA256 atas canonical request."""

    def __init__(self, device_token_plain: str):
        self._key = hashlib.sha256(device_token_plain.encode()).hexdigest().encode()

    def canonical_request(
        self, method: str, path: str, timestamp: int, nonce: str, body: bytes
    ) -> str:
        body_hash = hashlib.sha256(body).hexdigest()
        return "\n".join([method.upper(), path, str(timestamp), nonce, body_hash])

    def sign(self, method: str, path: str, timestamp: int, nonce: str, body: bytes) -> str:
        canonical = self.canonical_request(method, path, timestamp, nonce, body)
        return hmac.new(self._key, canonical.encode(), hashlib.sha256).hexdigest()

    def headers(
        self,
        device_id: str,
        method: str,
        path: str,
        body: bytes = b"",
        timestamp: int | None = None,
        nonce: str | None = None,
    ) -> dict[str, str]:
        """Bangun header lengkap untuk satu request."""
        ts = int(time.time()) if timestamp is None else timestamp
        nn = nonce or self.new_nonce()
        signature = self.sign(method, path, ts, nn, body)
        return {
            "X-Device-Id": device_id,
            "X-Bridge-Timestamp": str(ts),
            "X-Bridge-Nonce": nn,
            "X-Bridge-Signature": signature,
        }

    @staticmethod
    def new_nonce() -> str:
        """Nonce acak per request (16 byte hex)."""
        return secrets.token_hex(16)
