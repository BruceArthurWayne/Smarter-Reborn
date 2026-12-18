#!/usr/bin/env python3
"""Passive monitor (experimental).

Polls bridge status (if reachable/authorized), local ARP/DHCP snapshot, and DNS checks.
Writes JSONL records. No secrets. No device control.
"""
from __future__ import annotations
import argparse, json, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "..", "research"))
sys.path.insert(0, os.path.join(ROOT, "..", "app", "backend"))
sys.path.insert(0, os.path.join(ROOT, '..', 'app', 'backend'))
from openblinkup.diagnostics import get_esp32_bridge_status, dns_check
try:
    from network_diagnostics import read_dhcp_leases
    from discovery import read_arp_table, ping
except Exception:
    def read_dhcp_leases(): return {"accessible": False, "files_found": [], "leases": [], "note": "unavailable"}
    def read_arp_table(): return []
    def ping(ip, timeout_s=1.0): return {"ip": ip, "reachable": False, "error": "unavailable"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bridge-url', default=os.environ.get('OPENBLINKUP_BRIDGE_URL',''))
    ap.add_argument('--target-ip', default='')
    ap.add_argument('--interval', type=float, default=10.0)
    ap.add_argument('--count', type=int, default=1)
    ap.add_argument('--out', default='')
    ap.add_argument('--dns', nargs='*', default=['smarter.am','smarter-live.appspot.com','status.electricimp.com'])
    args = ap.parse_args()

    for i in range(max(1,args.count)):
        rec = {
            'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'bridge': get_esp32_bridge_status(args.bridge_url),
            'dns': dns_check(args.dns),
            'arp_count': len(read_arp_table()),
        }
        if args.target_ip:
            rec['target_ip'] = args.target_ip
            rec['target_ping'] = ping(args.target_ip, timeout_s=1.0)
            leases = read_dhcp_leases()
            rec['target_lease'] = next((l for l in leases.get('leases',[]) if l.get('ip')==args.target_ip), None)
            rec['dhcp_accessible'] = leases.get('accessible')
        line = json.dumps(rec, ensure_ascii=False)
        print(line)
        if args.out:
            with open(args.out,'a',encoding='utf-8') as f: f.write(line+'\n')
        if i < args.count-1:
            time.sleep(max(1.0, args.interval))
if __name__ == '__main__':
    main()
