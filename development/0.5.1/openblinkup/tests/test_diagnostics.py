import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from openblinkup.diagnostics import dns_check

class TestDiagnostics(unittest.TestCase):
    def test_dns_check_shape(self):
        rows = dns_check(['invalid.invalid'])
        self.assertIsInstance(rows, list)
        self.assertEqual(rows[0]['host'], 'invalid.invalid')
        self.assertIn('ok', rows[0])

if __name__ == '__main__':
    unittest.main()
