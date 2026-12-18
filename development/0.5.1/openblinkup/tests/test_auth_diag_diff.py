import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scripts.auth_diag import extract_device_records, diff_device_records


def fixture_mac(n):
    return ':'.join(['02'] + ['00'] * 4 + [f'{n:02x}'])

OLD_REPORT = {
    "router": {
        "actions": [
            {"action": "GetDevices", "result": {"devices": [
                {"macAddress": fixture_mac(1), "ipAddress": "192.0.2.1", "hostName": "iKettle"},
                {"macAddress": fixture_mac(2), "ipAddress": "192.0.2.2", "hostName": "phone"},
            ]}},
            {"action": "GetDHCPClientLeases", "result": {"dhcpLeases": [
                {"macAddress": fixture_mac(1), "ipAddress": "192.0.2.1"},
            ]}},
        ]
    }
}

NEW_REPORT = {
    "router": {
        "actions": [
            {"action": "GetDevices", "result": {"devices": [
                {"macAddress": fixture_mac(1), "ipAddress": "192.0.2.1", "hostName": "iKettle"},
                {"macAddress": fixture_mac(3), "ipAddress": "192.0.2.3", "hostName": "laptop"},
            ]}},
        ]
    }
}


class TestDeviceRecordDiff(unittest.TestCase):
    def test_extract_normalizes_mac_and_dedupes(self):
        recs = extract_device_records(OLD_REPORT)
        macs = [r['mac'] for r in recs]
        self.assertIn(fixture_mac(1), macs)
        self.assertEqual(macs.count(fixture_mac(1)), 1)

    def test_diff_added_removed(self):
        diff = diff_device_records(extract_device_records(OLD_REPORT), extract_device_records(NEW_REPORT))
        added = {(r['mac'], r['ip']) for r in diff['added']}
        removed = {(r['mac'], r['ip']) for r in diff['removed']}
        self.assertIn((fixture_mac(3), '192.0.2.3'), added)
        self.assertIn((fixture_mac(2), '192.0.2.2'), removed)
        self.assertEqual(diff['common_count'], 1)

    def test_empty_inputs(self):
        diff = diff_device_records([], [])
        self.assertEqual(diff, {'added': [], 'removed': [], 'common_count': 0})


if __name__ == '__main__':
    unittest.main()
