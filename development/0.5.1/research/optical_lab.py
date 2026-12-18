"""
Isolated optical BlinkUp testing laboratory (EXPERIMENTAL, NON-SENSITIVE ONLY).

Safety / scope:
- Uses ONLY synthetic test payloads (never real Wi-Fi passwords, never enrollment tokens).
- Does NOT implement or claim official Electric Imp BlinkUp enrollment encoding.
- Does NOT transmit anything by itself; browser UI can visualize a synthetic pattern only after
  explicit user confirmation and flashing-light warning.
- Intended for timing/UX experiments and documentation, not for provisioning real appliances.

What is verified (from public Electric Imp docs):
- BlinkUp transmits data optically via screen brightness modulation.
- Two modes are described publicly: fixed-rate (max/min, ~60Hz) and tri-level (max/mid/min)
  with embedded clock data allowing faster operation depending on transmitter.

What is NOT verified/implemented here:
- Official payload structure, checksums, encryption/obfuscation, enrollment token format.
- Any ability to provision a Smarter production device or change cloud ownership.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

SYNTHETIC_TEST_SSID = "LAB_TEST_SSID_24G"
SYNTHETIC_TEST_PASSWORD = "LAB_TEST_PASSWORD_NOT_REAL"  # non-sensitive dummy, never a real credential

PUBLIC_FACTS = {
    "official_repos": [
        {"name": "electricimp/BlinkUpSDK-iOS", "url": "https://github.com/electricimp/BlinkUpSDK-iOS", "status": "official_distribution_wrapper", "notes": "Swift Package/submodule distribution; SDK binaries/docs require Electric Imp customer context."},
        {"name": "electricimp/BlinkUpSDK-Android", "url": "https://github.com/electricimp/BlinkUpSDK-Android", "status": "official_distribution_wrapper", "notes": "Submodule distribution; includes SDK artifacts/docs for customer use."},
        {"name": "electricimp/cordova-plugin-blinkup", "url": "https://github.com/electricimp/cordova-plugin-blinkup", "status": "official_plugin_wrapper", "notes": "Cordova wrapper; requires private BlinkUp SDK binaries/API key."},
        {"name": "electricimp/BluetoothBlinkUp", "url": "https://github.com/electricimp/BluetoothBlinkUp", "status": "official_sample_bt_alternative", "notes": "BLE provisioning sample (not optical BlinkUp payload encoding)."},
    ],
    "public_optical_notes": [
        "BlinkUp encodes data into screen brightness flashes read by an imp photosensor (Electric Imp docs).",
        "Public docs describe two optical modes: max/min brightness at fixed rate (60Hz), and tri-level (max/mid/min) with embedded clock data for faster transmission.",
        "BlinkUp payload includes Wi-Fi config and enrollment token/plan data (per Electric Imp docs); exact wire format is not publicly documented in the SDK repos.",
        "SDK use requires BlinkUp API key / Electric Imp customer relationship (docs state this).",
    ],
    "unknowns_not_publicly_verified": [
        "Exact optical frame/bit encoding, preamble, CRC/checksum, interleaving, and payload schema.",
        "Exact token/enrollment blob format and any signing/obfuscation used by official SDK.",
        "Whether Wi-Fi-only reconfiguration can be accepted by a production Smarter imp without affecting/validating enrollment ownership (must assume not safe/unsupported without vendor docs).",
    ],
}


def synthetic_payload() -> Dict[str, Any]:
    # Non-sensitive dummy payload for lab visualization only.
    return {
        "lab_only": True,
        "type": "synthetic_test_pattern",
        "ssid": SYNTHETIC_TEST_SSID,
        "password": SYNTHETIC_TEST_PASSWORD,
        "note": "NON-SENSITIVE TEST DATA ONLY. Not a real BlinkUp enrollment payload.",
    }


def _bytes_to_bits(data: bytes) -> List[int]:
    bits: List[int] = []
    for b in data:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    return bits


def generate_synthetic_pattern(mode: str = "binary_60hz", frame_ms: int = 16) -> Dict[str, Any]:
    """
    Generate a synthetic visual pattern for lab testing only.
    - binary_60hz: two levels (dark/light) toggled per frame (~60fps default)
    - trilevel_clocked: three symbolic levels (dark/mid/light) with a simple clock-like alternation
      for UI timing experiments. NOT the official Electric Imp tri-level encoding.
    """
    payload = synthetic_payload()
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:16]
    # Prefix with a visible marker for lab use only (not EI-compatible)
    marker = b"SR-LABv1:"
    blob = marker + raw
    bits = _bytes_to_bits(blob)

    mode = (mode or "binary_60hz").lower()
    if mode not in {"binary_60hz", "trilevel_clocked"}:
        mode = "binary_60hz"
    frame_ms = max(8, min(100, int(frame_ms or 16)))

    frames: List[Dict[str, Any]] = []
    if mode == "binary_60hz":
        # Simple on/off per bit (synthetic). No EI preamble/encoding.
        for bit in bits:
            frames.append({"level": "light" if bit else "dark", "ms": frame_ms})
    else:
        # Synthetic tri-level: encode bit in light/dark, insert mid as clock separator every bit.
        for bit in bits:
            frames.append({"level": "light" if bit else "dark", "ms": frame_ms})
            frames.append({"level": "mid", "ms": frame_ms})

    return {
        "ok": True,
        "experimental": True,
        "verified_official_encoding": False,
        "mode": mode,
        "frame_ms": frame_ms,
        "frame_count": len(frames),
        "estimated_duration_ms": len(frames) * frame_ms,
        "payload_sha256_16": digest,
        "payload_preview": {"type": payload["type"], "ssid": payload["ssid"], "lab_only": True},
        "frames": frames[:4000],  # cap
        "warnings": [
            "EXPERIMENTAL SYNTHETIC PATTERN ONLY. Not compatible with Electric Imp BlinkUp.",
            "Do not use with real appliances. Do not use real Wi-Fi passwords or enrollment tokens.",
            "Flashing light hazard: explicit user confirmation required before any on-screen playback.",
        ],
    }


def lab_info() -> Dict[str, Any]:
    return {
        "name": "BlinkUp Optical Lab (isolated experimental)",
        "experimental": True,
        "safe_defaults": {
            "uses_real_wifi_passwords": False,
            "uses_real_enrollment_tokens": False,
            "targets_real_appliances": False,
            "modifies_firmware": False,
        },
        "public_facts": PUBLIC_FACTS,
        "synthetic_test_payload": {"ssid": SYNTHETIC_TEST_SSID, "password": "<NON_SENSITIVE_TEST_PASSWORD>", "lab_only": True},
        "recommended_next_steps": [
            "Use official Electric Imp SDK (customer/API-key gated) for any real BlinkUp transmission.",
            "Use BLE BlinkUp path (BTLEBlinkUp) where supported by hardware/app (still requires official enrollment/token flow).",
            "For Smarter production devices, treat cloud enrollment/ownership as vendor-controlled unless vendor authorizes migration.",
        ],
    }
