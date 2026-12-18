"""Experimental BlinkUp-style encoder.

Produces reference byte frames and symbol schedules for browser/ESP32 experiments.
NOT verified compatible with real Electric Imp/Smarter devices.
No secrets are logged. Callers must avoid passing real credentials in tests.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

from .protocol import (
    TLVPacket,
    StringPacket,
    TYPE_WIFI_SSID,
    TYPE_WIFI_PASSWORD,
    TYPE_ENROLLMENT_TOKEN,
    TYPE_WPS_PIN,
    TYPE_CLEAR,
    build_body,
    build_frame,
    bytes_to_bits_msb,
    bytes_to_bits_lsb,
    SYNC_BYTE_AA,
    SYNC_BYTE_55,
    PREAMBLE_BYTE,
)


@dataclass
class EncodeOptions:
    # framing
    frame_variant: str = "patent_tlv"   # patent_tlv | rsaxvc_string
    sync_byte: int = SYNC_BYTE_AA       # 0xAA or 0x55
    sync_bytes: int = 8
    preamble_byte: int = PREAMBLE_BYTE
    crc_variant: str = "crc16_arc"      # crc16_arc|crc16_buypass|crc16_modbus|crc16_ccitt_false
    length_includes_crc: bool = False
    crc_big_endian: bool = True
    bit_order: str = "msb"              # msb|lsb
    # optical symbol mapping (experimental)
    mode: str = "binary"                # binary|trilevel
    frame_ms: int = 33                  # symbol duration
    interframe_gap_ms: int = 0
    repeat: int = 1
    idle_ms_before: int = 0
    idle_ms_after: int = 0
    # binary mapping
    bit1_level: str = "light"
    bit0_level: str = "dark"
    # trilevel mapping
    trilevel_data_1: str = "light"
    trilevel_data_0: str = "dark"
    trilevel_clock: str = "mid"


def build_wifi_body(*, ssid: str, password: str = "", enrollment_token: str = "", include_dummy_token: bool = False, frame_variant: str = "patent_tlv") -> bytes:
    """Build body.

    IMPORTANT: Real enrollment tokens are manufacturer-controlled. This function only
    accepts user-supplied token strings for local encoding experiments; it does NOT
    fetch/generate tokens. For safe tests use dummy non-sensitive values.
    """
    packets: List[bytes] = []
    use_tlv = frame_variant == "patent_tlv"
    def add(type_id: int, value: str):
        if use_tlv:
            packets.append(TLVPacket(type_id, value.encode("utf-8")).encode())
        else:
            packets.append(StringPacket(type_id, value).encode())

    if enrollment_token:
        add(TYPE_ENROLLMENT_TOKEN, enrollment_token)
    elif include_dummy_token:
        add(TYPE_ENROLLMENT_TOKEN, "DUMMY_TOKEN_NOT_REAL")
    add(TYPE_WIFI_SSID, ssid)
    if password:
        add(TYPE_WIFI_PASSWORD, password)
    return build_body(packets)


def frame_to_symbols(frame: bytes, options: Optional[EncodeOptions] = None) -> Dict:
    opt = options or EncodeOptions()
    mode = (opt.mode or "binary").lower()
    if mode not in {"binary", "trilevel"}:
        mode = "binary"
    frame_ms = max(5, min(500, int(opt.frame_ms)))
    bits = bytes_to_bits_lsb(frame) if opt.bit_order == "lsb" else bytes_to_bits_msb(frame)

    frames: List[Dict] = []
    if mode == "binary":
        for bit in bits:
            frames.append({"level": opt.bit1_level if bit else opt.bit0_level, "ms": frame_ms})
    else:
        for bit in bits:
            frames.append({"level": opt.trilevel_data_1 if bit else opt.trilevel_data_0, "ms": frame_ms})
            frames.append({"level": opt.trilevel_clock, "ms": frame_ms})

    seq: List[Dict] = []
    if opt.idle_ms_before > 0:
        seq.append({"level": "dark", "ms": int(opt.idle_ms_before)})
    gap = max(0, int(opt.interframe_gap_ms))
    for i in range(max(1, int(opt.repeat))):
        seq.extend(frames)
        if gap and i != max(1, int(opt.repeat)) - 1:
            seq.append({"level": "dark", "ms": gap})
    if opt.idle_ms_after > 0:
        seq.append({"level": "dark", "ms": int(opt.idle_ms_after)})

    return {
        "experimental": True,
        "verified_compatible": False,
        "mode": mode,
        "frame_ms": frame_ms,
        "bit_order": opt.bit_order,
        "bit_count": len(bits),
        "symbol_count": len(seq),
        "estimated_duration_ms": sum(s["ms"] for s in seq),
        "symbols": seq,
    }


def encode_wifi_experimental(*, ssid: str, password: str = "", enrollment_token: str = "", include_dummy_token: bool = False, options: Optional[EncodeOptions] = None) -> Dict:
    opt = options or EncodeOptions()
    body = build_wifi_body(ssid=ssid, password=password, enrollment_token=enrollment_token, include_dummy_token=include_dummy_token, frame_variant=opt.frame_variant)
    frame = build_frame(
        body,
        sync_bytes=opt.sync_bytes,
        sync_byte=opt.sync_byte,
        preamble_byte=opt.preamble_byte,
        crc_variant=opt.crc_variant,  # type: ignore
        length_includes_crc=opt.length_includes_crc,
        crc_big_endian=opt.crc_big_endian,
    )
    sym = frame_to_symbols(frame, opt)
    return {
        "ok": True,
        "experimental": True,
        "verified_compatible": False,
        "format": opt.frame_variant,
        "config": {k: v for k, v in asdict(opt).items() if k not in {"symbols"}},
        "body_len": len(body),
        "frame_len": len(frame),
        "frame_hex": frame.hex(),
        "meta": {
            "ssid_length": len(ssid.encode("utf-8")),
            "password_provided": bool(password),
            "enrollment_token_provided": bool(enrollment_token),
            "used_dummy_token": bool((not enrollment_token) and include_dummy_token),
        },
        **sym,
    }


# backward-compatible alias
def build_wifi_tlv_body(ssid: str, password: str = "", enrollment_token: str = "", include_dummy_token: bool = False) -> bytes:
    return build_wifi_body(ssid=ssid, password=password, enrollment_token=enrollment_token, include_dummy_token=include_dummy_token, frame_variant='patent_tlv')
