import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from openblinkup.protocol import (
    crc16, crc16_arc, build_frame, TLVPacket, bytes_to_bits_msb, bits_to_bytes_msb,
    PREAMBLE_BYTE, SYNC_BYTE_AA, SYNC_BYTE_55
)

class TestProtocol(unittest.TestCase):
    def test_crc16_arc_known_vector(self):
        # CRC-16/ARC check value for "123456789" is 0xBB3D
        self.assertEqual(crc16_arc(b"123456789"), 0xBB3D)
        self.assertEqual(crc16(b"123456789", variant='crc16_arc'), 0xBB3D)

    def test_crc16_empty(self):
        self.assertEqual(crc16_arc(b""), 0x0000)

    def test_tlv_packet_encode(self):
        p = TLVPacket(1, b"abc")
        self.assertEqual(p.encode(), b"\x01\x03abc")

    def test_build_frame_patent_structure_crc_arc(self):
        body = TLVPacket(1, b"TEST").encode()
        frame = build_frame(body, sync_bytes=8, sync_byte=SYNC_BYTE_AA, crc_variant='crc16_arc')
        self.assertEqual(frame[:8], bytes([SYNC_BYTE_AA]) * 8)
        self.assertEqual(frame[8], PREAMBLE_BYTE)
        self.assertEqual(frame[9], len(body))
        self.assertEqual(frame[10:10+len(body)], body)
        self.assertEqual(len(frame), 8 + 1 + 1 + len(body) + 2)
        c = crc16(bytes([len(body)]) + body, variant='crc16_arc')
        self.assertEqual(frame[-2:], bytes([(c >> 8) & 0xFF, c & 0xFF]))

    def test_build_frame_supports_sync_55(self):
        body = TLVPacket(7, b"").encode()
        frame = build_frame(body, sync_bytes=4, sync_byte=SYNC_BYTE_55, crc_variant='crc16_arc')
        self.assertEqual(frame[:4], bytes([SYNC_BYTE_55]) * 4)

    def test_bits_roundtrip(self):
        data = b"\xAA\x2A\x00\xff"
        bits = bytes_to_bits_msb(data)
        self.assertEqual(len(bits), 32)
        self.assertEqual(bits_to_bytes_msb(bits), data)

if __name__ == '__main__':
    unittest.main()
