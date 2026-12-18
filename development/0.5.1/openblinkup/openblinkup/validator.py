"""Protocol validation helpers (experimental).

Validates generated frames against *documented* structural constraints.
This does NOT prove compatibility with real Electric Imp/Smarter devices.
"""
from __future__ import annotations
from typing import Dict, Any
from .protocol import crc16, PREAMBLE_BYTE, SYNC_BYTE_AA, SYNC_BYTE_55


def validate_frame(frame: bytes, *, expected_sync_bytes: int = 8, expected_sync_byte: int = SYNC_BYTE_AA, expected_preamble: int = PREAMBLE_BYTE, crc_variant: str = "crc16_arc", length_includes_crc: bool = False, crc_big_endian: bool = True) -> Dict[str, Any]:
    checks = []
    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("min_length", len(frame) >= expected_sync_bytes + 1 + 1 + 2, f"len={len(frame)}")
    add("sync_bytes", frame[:expected_sync_bytes] == bytes([expected_sync_byte]) * expected_sync_bytes, f"expected {expected_sync_bytes}x{hex(expected_sync_byte)}")
    if len(frame) > expected_sync_bytes:
        add("preamble", frame[expected_sync_bytes] == expected_preamble, f"actual={hex(frame[expected_sync_bytes])} expected={hex(expected_preamble)}")
    else:
        add("preamble", False, "frame too short")

    body_len = None
    if len(frame) >= expected_sync_bytes + 2:
        length_field = frame[expected_sync_bytes + 1]
        body_len = length_field - 2 if length_includes_crc else length_field
        add("length_field_range", 0 <= body_len <= 255, f"length_field={length_field} body_len={body_len}")
        expected_total = expected_sync_bytes + 1 + 1 + body_len + 2
        add("total_length_matches", len(frame) == expected_total, f"expected_total={expected_total} actual={len(frame)}")
    else:
        add("length_field_range", False, "frame too short")
        add("total_length_matches", False, "frame too short")

    crc_ok = False
    if body_len is not None and len(frame) == expected_sync_bytes + 1 + 1 + body_len + 2:
        body = frame[expected_sync_bytes + 2 : expected_sync_bytes + 2 + body_len]
        crc_input = bytes([frame[expected_sync_bytes + 1]]) + body
        c = crc16(crc_input, variant=crc_variant)  # type: ignore
        actual = frame[-2:]
        expected = bytes([(c >> 8) & 0xFF, c & 0xFF]) if crc_big_endian else bytes([c & 0xFF, (c >> 8) & 0xFF])
        crc_ok = actual == expected
        add("crc", crc_ok, f"expected={expected.hex()} actual={actual.hex()} variant={crc_variant}")
    else:
        add("crc", False, "cannot evaluate")

    ok = all(c["ok"] for c in checks)
    return {
        "ok": ok,
        "experimental": True,
        "verified_device_compatible": False,
        "checks": checks,
        "summary": f"{sum(1 for c in checks if c['ok'])}/{len(checks)} checks passed",
    }
