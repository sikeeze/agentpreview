"""Penyimpanan device token (BRIDGE_DESIGN §9).

Token disimpan di file JSON dengan permission ketat. Di Windows, ACL default
folder user sudah membatasi akses; kita set getattr hanya-user via os.chmod
saat file di-posix. Token tidak pernah di-log (ADR-010).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

TOKEN_FILE_MODE = 0o600


class TokenStoreError(Exception):
    """Token store tidak bisa dibaca/tulis."""


class TokenStore:
    """Ambil/simpan device_id + device_token ke file lokal."""

    def __init__(self, path: Path):
        self._path = path

    def save(self, device_id: str, device_token: str) -> None:
        payload = {"device_id": device_id, "device_token": device_token}
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self._path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, TOKEN_FILE_MODE)
        try:
            os.write(fd, json.dumps(payload).encode())
        finally:
            os.close(fd)
        self._chmod_strict()

    def load(self) -> tuple[str, str]:
        """Kembalikan (device_id, device_token). Raise bila hilang."""
        if not self._path.exists():
            raise TokenStoreError(f"Token store tidak ditemukan: {self._path}")
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise TokenStoreError(f"Token store rusak: {exc}") from exc
        device_id = payload.get("device_id")
        token = payload.get("device_token")
        if not device_id or not token:
            raise TokenStoreError("Token store tidak lengkap")
        return device_id, token

    def clear(self) -> None:
        """Hapus token (mis. setelah revoke dari server)."""
        self._path.unlink(missing_ok=True)

    def _chmod_strict(self) -> None:
        """Set permission hanya-user (POSIX). Windows: no-op (ACL)."""
        if os.name == "posix":
            os.chmod(self._path, TOKEN_FILE_MODE)
