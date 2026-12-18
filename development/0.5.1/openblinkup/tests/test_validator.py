import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from openblinkup.encoder import encode_wifi_experimental, EncodeOptions
from openblinkup.validator import validate_frame

class TestValidator(unittest.TestCase):
    def test_validate_generated_frame(self):
        res = encode_wifi_experimental(ssid='LAB', password='LAB_TEST_PASSWORD_NOT_REAL', include_dummy_token=True, options=EncodeOptions())
        frame = bytes.fromhex(res['frame_hex'])
        v = validate_frame(frame)
        self.assertTrue(v['ok'])
        self.assertFalse(v['verified_device_compatible'])
    def test_validate_bad_crc(self):
        res = encode_wifi_experimental(ssid='LAB', password='X', include_dummy_token=True, options=EncodeOptions())
        frame = bytearray(bytes.fromhex(res['frame_hex']))
        frame[-1] ^= 0xFF
        v = validate_frame(bytes(frame))
        self.assertFalse(v['ok'])
if __name__ == '__main__':
    unittest.main()
