"""Test HMAC signer (BRIDGE_DESIGN §9).

Memvalidasi canonical request + signature yang dipakai server
(app/Http/Middleware/AuthenticateBridge.php).Tes kompatibilitas:
signature Python harus sama dengan hash_hmac PHP.
"""

from __future__ import annotations

import hashlib
import hmac

from app.security.hmac import HmacSigner

DEVICE_TOKEN = "testsecrettoken123456789012345678901234567"


def test_canonical_request_format():
    signer = HmacSigner(DEVICE_TOKEN)
    canonical = signer.canonical_request(
        "post", "/api/v1/bridge/heartbeat", 1700000000, "abc123", b'{"a":1}'
    )
    expected = "\n".join(
        ["POST", "/api/v1/bridge/heartbeat", "1700000000", "abc123", hashlib.sha256(b'{"a":1}').hexdigest()]
    )
    assert canonical == expected


def test_signature_matches_reference():
    """Signature harus sama dengan implementasi referensi PHP:
    hash_hmac('sha256', canonical, sha256(token))
    """
    signer = HmacSigner(DEVICE_TOKEN)
    signature = signer.sign("POST", "/api/v1/bridge/heartbeat", 1700000000, "abc123", b"{}")
    key = hashlib.sha256(DEVICE_TOKEN.encode()).hexdigest().encode()
    canonical = "POST\n/api/v1/bridge/heartbeat\n1700000000\nabc123\n" + hashlib.sha256(b"{}").hexdigest()
    expected = hmac.new(key, canonical.encode(), hashlib.sha256).hexdigest()
    assert signature == expected


def test_headers_lengkap():
    signer = HmacSigner(DEVICE_TOKEN)
    headers = signer.headers("device-uuid", "POST", "/api/v1/bridge/heartbeat", b"{}")
    assert headers["X-Device-Id"] == "device-uuid"
    assert "X-Bridge-Timestamp" in headers
    assert "X-Bridge-Nonce" in headers
    assert "X-Bridge-Signature" in headers


def test_nonce_unik():
    assert HmacSigner.new_nonce() != HmacSigner.new_nonce()


def test_signature_berubah_saat_body_berubah():
    signer = HmacSigner(DEVICE_TOKEN)
    sig1 = signer.sign("POST", "/x", 1, "n", b"{}")
    sig2 = signer.sign("POST", "/x", 1, "n", b'{"b":2}')
    assert sig1 != sig2
