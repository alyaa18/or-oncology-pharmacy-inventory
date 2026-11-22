"""Make src/orinv importable when pytest runs from the repository root.

    python -m pytest tests/...

The pipeline scripts insert ``src`` into ``sys.path`` themselves; tests rely on
this conftest doing the same once for the whole test package. Path setup only -
no test logic (shared infrastructure for both owners' test modules).
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
