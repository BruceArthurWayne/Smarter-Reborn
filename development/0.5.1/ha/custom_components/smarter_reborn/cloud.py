"""Cloud adapters (experimental, read-only).

IMPORTANT:
- Original Smarter cloud backend for Electric Imp appliances has been unreliable/changed historically.
- This adapter does NOT invent endpoints. It only models configured/unknown status.
- No control commands are sent.

Research (verified from smarter-client==0.2.4 source, downloaded locally):
- PyPI package exists and was inspected (MIT, @kbirger).
- Uses Firebase Auth + Realtime Database (project: smarter-live) via pyrebase-air.
- Managed device wrapper present only for Smarter Kettle V3 (SMKET01).
- No Coffee V2 (SMC01) or FridgeCam (SFC01) wrappers/endpoints found.
- Upstream HA integration archived; users report cloud/enrollment failures (issue #91).
"""
from __future__ import annotations
from typing import Any

from .device import DeviceState

SMARTER_CLIENT_PYPI = {
    "name": "smarter-client",
    "version": "0.2.4",
    "pypi_available": True,  # verified 2026-12-16
    "supports_models": ["SMKET01"],
    "coffee_v2_support": False,
    "fridgecam_support": False,
    "backend": "firebase_realtime_db_smarter-live (historical; unverified live)",
    "evidence": "pypi_sdist_inspected",
}


class CloudAdapter:
    name = "cloud_original"

    async def probe(self, device: DeviceState, creds: Any = None) -> dict[str, Any]:
        # No verified live Smarter V3 cloud API in this project.
        return {
            "available": False,
            "status": "unknown",
            "reason": "No verified working Smarter V3 cloud API for this device. Upstream integration archived due to manufacturer cloud issues; issue #91 reports API/enrollment failures.",
            "evidence": "research_only",
            "smarter_client_pypi": SMARTER_CLIENT_PYPI,
        }


class FirebaseAdapter:
    name = "firebase_legacy"

    async def probe(self, device: DeviceState, creds: Any = None) -> dict[str, Any]:
        has_creds = bool(getattr(creds, "has_smarter", lambda: False)())
        supported = device.model.upper() in {"KETTLE_SMKET01", "SMKET01"}
        return {
            "available": False,
            "status": "unknown",
            "configured_credentials": has_creds,
            "model_supported_by_smarter_client_0_2_4": supported,
            "reason": (
                "Legacy firebase/smarter-client 0.2.4 path exists for Kettle V3 only, but live backend/enrollment is unverified/broken per reports. "
                "Coffee V2 and FridgeCam are not supported by smarter-client 0.2.4."
            ),
            "evidence": "research_only",
            "smarter_client_pypi": SMARTER_CLIENT_PYPI,
            "safe_action": "read_only_login_test_only_with_explicit_approval",
        }
