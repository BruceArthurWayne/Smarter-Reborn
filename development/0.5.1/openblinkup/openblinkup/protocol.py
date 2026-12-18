"""BlinkUp-like protocol structures (EXPERIMENTAL / REFERENCE).

Public evidence is mixed across versions/implementations:
- US20140025795A1: sync 8 bytes 0xAA, preamble 0x2A, 1-byte total length,
  packets as (1 byte type, 1 byte length, N bytes data), 16-bit CRC over bytes
  between total length byte and CRC.
- rsaxvc.net (2018, smali RE): preamble described as 8 bytes of 0x55 (alternating 10101010),
  then 0x2A, then length; CRC table fingerprint matched Linux crc16.c (CRC-16/ARC, poly 0x8005 reflected / 0xA001 table).
  Payload described as type + UTF8 string + NUL (possible version difference).

This module supports configurable variants for bench testing/documentation.
It does NOT claim wire-compatibility with production Smarter/Electric Imp devices.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Literal

CRCVariant = Literal["crc16_arc", "crc16_buypass", "crc16_modbus", "crc16_ccitt_false"]
FrameVariant = Literal["patent_tlv", "rsaxvc_string"]

SYNC_BYTE_AA = 0xAA
SYNC_BYTE_55 = 0x55
PREAMBLE_BYTE = 0x2A

# Packet type IDs reported by rsaxvc writeup (unverified for current production devices)
TYPE_WIFI_SSID = 1
TYPE_WPS_PIN = 3
TYPE_FW_UPGRADE = 4
TYPE_ENROLLMENT_TOKEN = 5
TYPE_WIFI_PASSWORD = 6
TYPE_CLEAR = 7


def crc16_arc(data: bytes, init: int = 0x0000, xorout: int = 0x0000) -> int:
    """CRC-16/ARC (poly 0x8005 reflected as 0xA001), LSB-first.
    Test vector: crc16_arc(b"123456789") == 0xBB3D.
    This matches the common Linux lib/crc16.c table fingerprint mentioned by rsaxvc.
    """
    crc = init & 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if (crc & 1) else (crc >> 1)
            crc &= 0xFFFF
    return (crc ^ xorout) & 0xFFFF


def crc16_buypass(data: bytes, init: int = 0x0000, xorout: int = 0x0000) -> int:
    """CRC-16/BUYPASS (poly 0x8005, MSB-first, unreflected).
    Test vector: 0xFEE8 for b"123456789".
    Included because it is an easy poly-0x8005 confusion case.
    """
    crc = init & 0xFFFF
    for b in data:
        crc ^= (b << 8) & 0xFFFF
        for _ in range(8):
            crc = ((crc << 1) ^ 0x8005) & 0xFFFF if (crc & 0x8000) else ((crc << 1) & 0xFFFF)
    return (crc ^ xorout) & 0xFFFF


def crc16_modbus(data: bytes) -> int:
    return crc16_arc(data, init=0xFFFF, xorout=0x0000)


def crc16_ccitt_false(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= (b << 8) & 0xFFFF
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else ((crc << 1) & 0xFFFF)
    return crc & 0xFFFF


def crc16(data: bytes, variant: CRCVariant = "crc16_arc") -> int:
    if variant == "crc16_arc":
        return crc16_arc(data)
    if variant == "crc16_buypass":
        return crc16_buypass(data)
    if variant == "crc16_modbus":
        return crc16_modbus(data)
    if variant == "crc16_ccitt_false":
        return crc16_ccitt_false(data)
    raise ValueError(f"unknown CRC variant: {variant}")


@dataclass
class TLVPacket:
    """Patent-style packet: type + length + data."""
    type_id: int
    data: bytes

    def encode(self) -> bytes:
        if not (0 <= self.type_id <= 255):
            raise ValueError("type_id must be 0..255")
        if len(self.data) > 255:
            raise ValueError("data too long (max 255)")
        return bytes([self.type_id, len(self.data)]) + bytes(self.data)


@dataclass
class StringPacket:
    """rsaxvc-style packet: type + utf8 string + NUL."""
    type_id: int
    text: str

    def encode(self) -> bytes:
        if not (0 <= self.type_id <= 255):
            raise ValueError("type_id must be 0..255")
        return bytes([self.type_id]) + self.text.encode("utf-8") + b"\x00"


def build_body(packets: Iterable[bytes]) -> bytes:
    return b"".join(packets)


def build_frame(
    body: bytes,
    *,
    sync_bytes: int = 8,
    sync_byte: int = SYNC_BYTE_AA,
    preamble_byte: int = PREAMBLE_BYTE,
    crc_variant: CRCVariant = "crc16_arc",
    length_includes_crc: bool = False,
    crc_big_endian: bool = True,
) -> bytes:
    """Build frame.

    Default follows patent structure with CRC-16/ARC (best-evidence default).
    - length is body length (1 byte) unless length_includes_crc is True.
    - CRC computed over [length_byte] + body.
    - CRC appended as big-endian (hi,lo) by default; configurable.
    """
    total_len = len(body) + (2 if length_includes_crc else 0)
    if total_len > 255:
        raise ValueError("body too long for 1-byte length field")
    length_byte = bytes([total_len])
    crc_input = length_byte + body
    c = crc16(crc_input, variant=crc_variant)
    crc_bytes = bytes([(c >> 8) & 0xFF, c & 0xFF]) if crc_big_endian else bytes([c & 0xFF, (c >> 8) & 0xFF])
    return (bytes([sync_byte & 0xFF]) * sync_bytes) + bytes([preamble_byte & 0xFF]) + length_byte + body + crc_bytes


def bytes_to_bits_msb(data: bytes) -> List[int]:
    bits: List[int] = []
    for b in data:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    return bits


def bytes_to_bits_lsb(data: bytes) -> List[int]:
    bits: List[int] = []
    for b in data:
        for i in range(0, 8):
            bits.append((b >> i) & 1)
    return bits


def bits_to_bytes_msb(bits: Iterable[int]) -> bytes:
    out = bytearray()
    cur = 0
    n = 0
    for bit in bits:
        cur = ((cur << 1) | (1 if bit else 0)) & 0xFF
        n += 1
        if n == 8:
            out.append(cur)
            cur = 0
            n = 0
    if n != 0:
        cur = (cur << (8 - n)) & 0xFF
        out.append(cur)
    return bytes(out)


# backward-compatible alias

def build_frame_patent(body: bytes, *, sync_bytes: int = 8) -> bytes:
    # historical default in this project was MSB-first CRC implementation; keep alias but default to ARC for evidence-based behavior.
    return build_frame(body, sync_bytes=sync_bytes, sync_byte=SYNC_BYTE_AA, preamble_byte=PREAMBLE_BYTE, crc_variant='crc16_arc')
