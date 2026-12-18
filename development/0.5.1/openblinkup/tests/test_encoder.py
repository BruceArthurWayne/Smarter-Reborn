import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from openblinkup.encoder import encode_wifi_experimental, EncodeOptions, build_wifi_tlv_body
from openblinkup.protocol import TYPE_WIFI_SSID, TYPE_WIFI_PASSWORD, TYPE_ENROLLMENT_TOKEN

class TestEncoder(unittest.TestCase):
    def test_build_wifi_tlv_body_contains_types(self):
        body = build_wifi_tlv_body(ssid='LAB', password='PWD', enrollment_token='TOK')
        self.assertTrue(body.startswith(bytes([TYPE_ENROLLMENT_TOKEN, 3]) + b'TOK'))
        self.assertIn(bytes([TYPE_WIFI_SSID, 3]) + b'LAB', body)
        self.assertIn(bytes([TYPE_WIFI_PASSWORD, 3]) + b'PWD', body)
    def test_encode_wifi_experimental_metadata_no_secrets(self):
        res = encode_wifi_experimental(ssid='LAB_TEST_SSID_24G', password='LAB_TEST_PASSWORD_NOT_REAL', include_dummy_token=False, options=EncodeOptions(mode='binary', frame_ms=16))
        self.assertTrue(res['ok'])
        self.assertTrue(res['experimental'])
        self.assertFalse(res['verified_compatible'])
        self.assertTrue(res['meta']['password_provided'])
        self.assertEqual(res['meta']['ssid_length'], len('LAB_TEST_SSID_24G'))
        self.assertNotIn('LAB_TEST_PASSWORD_NOT_REAL', str(res))
        self.assertNotIn('password', {k.lower() for k in res.keys()})
    def test_encode_trilevel_symbol_count(self):
        res = encode_wifi_experimental(ssid='X', password='', include_dummy_token=True, options=EncodeOptions(mode='trilevel', frame_ms=10))
        self.assertEqual(res['mode'], 'trilevel')
        self.assertEqual(res['symbol_count'], res['bit_count'] * 2)
        self.assertTrue(all(s['level'] in ('light','mid','dark') for s in res['symbols'][:10]))

if __name__ == '__main__':
    unittest.main()
