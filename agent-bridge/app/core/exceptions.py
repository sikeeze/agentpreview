"""Exception hierarchy bridge (BRIDGE_DESIGN §2)."""


class BridgeError(Exception):
    """Base error bridge."""


class BridgeConfigError(BridgeError):
    """Konfigurasi hilang/tidak valid."""


class UnsupportedOperation(BridgeError):
    """Adapter CLI tidak mendukung operasi ini (mis. interrupt pada Codex).

    Harus diterjemahkan ke result failed dengan alasan jelas, bukan crash.
    """


class AdapterError(BridgeError):
    """Kesalahan saat menjalankan adapter CLI."""


class QueueFullError(BridgeError):
    """Antrian lokal sudah penuh (bounded, lihat event_collector)."""
