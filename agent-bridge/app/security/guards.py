"""Guard validasi input bridge (BRIDGE_DESIGN §9)."""

from __future__ import annotations

from pathlib import Path

# Batas instruksi yang dikirim ke adapter (§16 Fase 2: instruction max 8192 byte).
INSTRUCTION_MAX_BYTES = 8192
INPUT_MAX_BYTES = 32 * 1024  # ADR-012 payload command


class InputGuard:
    """Validasi teks sebelum dikirim ke adapter CLI."""

    @staticmethod
    def validate_instruction(text: str) -> str:
        data = text.encode()
        if not data:
            raise ValueError("Instruksi tidak boleh kosong")
        if len(data) > INSTRUCTION_MAX_BYTES:
            raise ValueError(f"Instruksi melebihi {INSTRUCTION_MAX_BYTES} byte")
        return text

    @staticmethod
    def validate_input(text: str) -> str:
        data = text.encode()
        if not data:
            raise ValueError("Input tidak boleh kosong")
        if len(data) > INPUT_MAX_BYTES:
            raise ValueError(f"Input melebihi {INPUT_MAX_BYTES} byte")
        return text


class PathGuard:
    """Validasi project path di allowlist root (§9).

    Tolak path yang keluar dari root setelah resolve, termasuk symlink dan
    elemen `..`. Bridge hanya boleh mengeksekusi CLI di dalam root.
    """

    def __init__(self, allowed_roots: list[Path]):
        self._roots = [root.resolve() for root in allowed_roots]

    def validate(self, path: str | Path) -> Path:
        resolved = Path(path).resolve()
        for root in self._roots:
            try:
                resolved.relative_to(root)
                return resolved
            except ValueError:
                continue
        raise ValueError(f"Path di luar root yang diizinkan: {resolved}")
