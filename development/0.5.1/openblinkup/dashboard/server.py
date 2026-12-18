#!/usr/bin/env python3
"""OpenBlinkUp dashboard (experimental, local).

Serves:
- static dashboard UI
- encoder test API (non-sensitive dummy data by default; refuses non-dummy enrollment tokens)
- diagnostics APIs: bridge probe, ARP/DHCP/DNS snapshot

Safety: no Wi-Fi passwords are logged. Do not store credentials.
"""
from __future__ import annotations

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "..", "research"))
sys.path.insert(0, os.path.join(ROOT, "..", "app", "backend"))

from openblinkup.encoder import encode_wifi_experimental, EncodeOptions  # noqa
from openblinkup.diagnostics import get_esp32_bridge_status, dns_check  # noqa
from openblinkup.validator import validate_frame  # noqa
from openblinkup.protocol import crc16  # noqa

from openblinkup.cloud_diag import build_report  # noqa
from openblinkup.device_inventory import INVENTORY  # noqa

# best-effort local helpers
try:
    sys.path.insert(0, os.path.join(ROOT, "..", "app", "backend"))
    from network_diagnostics import read_dhcp_leases  # type: ignore
    from discovery import read_arp_table, ping, tcp_probe  # type: ignore
except Exception:
    def read_dhcp_leases():
        return {"accessible": False, "files_found": [], "leases": [], "note": "DHCP lease helper unavailable"}
    def read_arp_table():
        return []
    def ping(ip, timeout_s=1.0):
        return {"ip": ip, "reachable": False, "error": "ping helper unavailable"}
    def tcp_probe(ip, port, timeout=0.6):
        return {"ip": ip, "port": port, "open": False, "error": "probe helper unavailable"}

HOST = os.environ.get("OPENBLINKUP_HOST", "127.0.0.1")
PORT = int(os.environ.get("OPENBLINKUP_PORT", "8095"))
BRIDGE_URL = os.environ.get("OPENBLINKUP_BRIDGE_URL", "")


def json_bytes(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        msg = fmt % args
        for bad in ["password=", "passphrase=", "token=", "ssid="]:
            if bad in msg.lower():
                msg = "[REDACTED]"
        sys.stdout.write("[openblinkup] " + msg + "\n")

    def _send(self, status, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, obj):
        self._send(status, json_bytes(obj))

    def _read_json(self):
        n = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        p = urlparse(self.path)
        path = p.path
        qs = parse_qs(p.query)
        if path == "/api/health":
            return self._json(200, {"ok": True, "service": "openblinkup", "experimental": True, "bridge_url": BRIDGE_URL, "time": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        if path == "/api/inventory":
            return self._json(200, {"generated_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "devices": INVENTORY})
        if path == "/api/diagnostics/report":
            return self._json(200, build_report())
        if path == "/api/bridge/status":
            return self._json(200, get_esp32_bridge_status(BRIDGE_URL))
        if path == "/api/network/snapshot":
            target = (qs.get("ip") or [""])[0].strip()
            arp = read_arp_table()
            leases = read_dhcp_leases()
            target_lease = next((l for l in leases.get("leases", []) if l.get("ip") == target), None) if target else None
            target_arp = next((e for e in arp if e.get("ip") == target), None) if target else None
            return self._json(200, {
                "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "target_ip": target or None,
                "target_ping": ping(target, timeout_s=1.0) if target else None,
                "target_tcp_8080": tcp_probe(target, 8080, timeout=0.6) if target else None,
                "target_arp": target_arp,
                "target_dhcp_lease": target_lease,
                "arp_count": len(arp),
                "arp_entries": arp[:300],
                "dhcp": {"accessible": leases.get("accessible"), "files_found": leases.get("files_found", []), "lease_count": len(leases.get("leases", [])), "note": leases.get("note")},
                "limitations": [
                    "LAN-only visibility: cannot observe device-internal DNS/cloud requests.",
                    "DHCP lease files only visible when mounted/accessible on this host.",
                ]
            })
        if path == "/api/dns/check":
            hosts = qs.get("host") or ["smarter.am", "smarter-live.appspot.com", "status.electricimp.com"]
            return self._json(200, {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": dns_check(hosts)})
        if path == "/api/validate/vectors":
            # documented/public checks only
            v = crc16(b"123456789", variant="crc16_arc")
            return self._json(200, {
                "ok": v == 0xBB3D,
                "checks": [
                    {"name": "CRC-16/ARC('123456789') == 0xBB3D", "ok": v == 0xBB3D, "actual": hex(v), "source": "CRC-16/ARC standard + rsaxvc crc16 table fingerprint note"}
                ],
                "notes": ["No official full BlinkUp frame hex test vector publicly available."]
            })
        if path == "/api/encode/sample":
            sample = encode_wifi_experimental(ssid="LAB_TEST_SSID_24G", password="LAB_TEST_PASSWORD_NOT_REAL", include_dummy_token=True, options=EncodeOptions(mode="binary", frame_ms=33))
            frame = bytes.fromhex(sample["frame_hex"])
            sample["validation"] = validate_frame(frame, expected_sync_bytes=8, expected_sync_byte=sample["config"]["sync_byte"], expected_preamble=sample["config"]["preamble_byte"], crc_variant=sample["config"]["crc_variant"], length_includes_crc=sample["config"]["length_includes_crc"], crc_big_endian=sample["config"]["crc_big_endian"])
            sample["symbols"] = sample["symbols"][:64]
            sample["symbols_truncated"] = True
            return self._json(200, sample)

        # static
        if path == "/":
            path = "/index.html"
        static_root = os.path.abspath(os.path.join(ROOT, "dashboard"))
        fs = os.path.abspath(os.path.join(static_root, path.lstrip("/")))
        if not fs.startswith(static_root) or not os.path.exists(fs) or not os.path.isfile(fs):
            return self._json(404, {"error": "not found"})
        ctype = "text/html; charset=utf-8"
        if fs.endswith('.js'): ctype='application/javascript; charset=utf-8'
        elif fs.endswith('.css'): ctype='text/css; charset=utf-8'
        with open(fs,'rb') as f: body=f.read()
        return self._send(200, body, ctype)

    def do_POST(self):
        p = urlparse(self.path)
        path = p.path
        body = self._read_json()
        if path == "/api/encode":
            ssid = str(body.get("ssid") or "LAB_TEST_SSID_24G")
            password = str(body.get("password") or "")
            token = str(body.get("enrollment_token") or "")
            if token and token != "DUMMY_TOKEN_NOT_REAL":
                return self._json(400, {"ok": False, "error": "Real enrollment tokens are not accepted. Use DUMMY_TOKEN_NOT_REAL or leave empty. No token fabrication/bypass."})
            opt = EncodeOptions(
                frame_variant=str(body.get("frame_variant") or "patent_tlv"),
                sync_byte=int(body.get("sync_byte") or 0xAA),
                sync_bytes=int(body.get("sync_bytes") or 8),
                preamble_byte=int(body.get("preamble_byte") or 0x2A),
                crc_variant=str(body.get("crc_variant") or "crc16_arc"),
                length_includes_crc=bool(body.get("length_includes_crc") or False),
                crc_big_endian=bool(body.get("crc_big_endian", True)),
                bit_order=str(body.get("bit_order") or "msb"),
                mode=str(body.get("mode") or "binary"),
                frame_ms=int(body.get("frame_ms") or 33),
                interframe_gap_ms=int(body.get("interframe_gap_ms") or 0),
                repeat=int(body.get("repeat") or 1),
                idle_ms_before=int(body.get("idle_ms_before") or 0),
                idle_ms_after=int(body.get("idle_ms_after") or 0),
            )
            res = encode_wifi_experimental(ssid=ssid, password=password, enrollment_token=token, include_dummy_token=bool(body.get("include_dummy_token", True)) if not token else True, options=opt)
            frame = bytes.fromhex(res["frame_hex"])
            res["validation"] = validate_frame(frame, expected_sync_bytes=opt.sync_bytes, expected_sync_byte=opt.sync_byte, expected_preamble=opt.preamble_byte, crc_variant=opt.crc_variant, length_includes_crc=opt.length_includes_crc, crc_big_endian=opt.crc_big_endian)
            res["symbols"] = res["symbols"][:4000]
            res["symbols_truncated"] = len(res["symbols"]) >= 4000
            res["safety"] = {"real_enrollment_token_accepted": False, "credentials_logged": False, "hardware_transmit_performed": False}
            return self._json(200, res)
        return self._json(404, {"error":"not found"})


if __name__ == '__main__':
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"OpenBlinkUp dashboard on http://{HOST}:{PORT} (bridge={BRIDGE_URL})")
    server.serve_forever()
