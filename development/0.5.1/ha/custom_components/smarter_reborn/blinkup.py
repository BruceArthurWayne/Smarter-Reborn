"""OpenBlinkUp integration adapter (experimental, no transmit)."""
from __future__ import annotations
from typing import Any
import os


class OpenBlinkUpAdapter:
    name = "openblinkup"

    def status(self) -> dict[str, Any]:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../openblinkup"))
        exists = os.path.isdir(base)
        return {
            "available": exists,
            "status": "experimental" if exists else "unknown",
            "path": base,
            "notes": "Reference encoder/tests exist; real optical provisioning not verified on appliances. No transmit performed.",
        }
