"""Conftest: sys.path agar `import app.*` bekerja dari folder agent-bridge."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
