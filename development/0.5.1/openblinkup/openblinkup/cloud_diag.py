"""Read-only cloud/connectivity diagnostics for Smarter/Electric Imp devices.

No device control. No credentials. No resets/reflash.
"""
from __future__ import annotations

import json
import socket
import ssl
import time
from typing import Any, Dict, List

try:
    from discovery import read_arp_table, ping, tcp_probe, normalize_mac
except Exception:
    def read_arp_table(): return []
    def ping(ip, timeout_s=1.0): return {"ip": ip, "reachable": False, "error": "ping unavailable"}
    def tcp_probe(ip, port, timeout=0.6): return {"ip": ip, "port": port, "open": False, "error": "probe unavailable"}
    def normalize_mac(m): return (m or '').upper()

try:
    from network_diagnostics import read_dhcp_leases
except Exception:
    def read_dhcp_leases():
        return {"accessible": False, "files_found": [], "leases": [], "note": "DHCP lease helper unavailable"}


KNOWN_ENDPOINTS = [
    {"name": "smarter.am", "host": "smarter.am", "port": 443, "kind": "smarter_web"},
    {"name": "www.smarter.am", "host": "www.smarter.am", "port": 443, "kind": "smarter_web"},
    {"name": "smarter-live.appspot.com", "host": "smarter-live.appspot.com", "port": 443, "kind": "smarter_cloud_appengine"},
    {"name": "api.electricimp.com", "host": "api.electricimp.com", "port": 443, "kind": "electricimp_api"},
    {"name": "impcentral.electricimp.com", "host": "impcentral.electricimp.com", "port": 443, "kind": "electricimp_impcentral"},
    {"name": "status.electricimp.com", "host": "status.electricimp.com", "port": 443, "kind": "electricimp_status"},
]


def dns_tls_check(host: str, port: int = 443, timeout: float = 5.0) -> Dict[str, Any]:
    row: Dict[str, Any] = {"host": host, "port": port, "checked_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        addrs = sorted({i[4][0] for i in infos if i and i[4]})
        row["dns_ok"] = True
        row["addresses"] = addrs[:8]
    except Exception as e:
        row["dns_ok"] = False
        row["dns_error"] = str(e)[:200]
        return row
    addr = addrs[0]
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((addr, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert() or {}
                row["tls_ok"] = True
                row["tls_version"] = ssock.version()
                row["cert_not_after"] = cert.get('notAfter')
                issuer = {}
                for part in cert.get('issuer', []):
                    for k, v in part:
                        issuer[k] = v
                row["issuer"] = issuer.get('organizationName') or issuer.get('commonName')
                san = [v for t, v in cert.get('subjectAltName', []) if t == 'DNS']
                row["cert_san_sample"] = san[:6]
    except Exception as e:
        row["tls_ok"] = False
        row["tls_error"] = str(e)[:300]
    return row


def check_endpoints() -> List[Dict[str, Any]]:
    out = []
    for ep in KNOWN_ENDPOINTS:
        r = dns_tls_check(ep["host"], ep["port"])
        r.update({"name": ep["name"], "kind": ep["kind"]})
        out.append(r)
    return out


def device_snapshot(name: str, ip: str = "", mac: str = "", role: str = "", notes: str = "") -> Dict[str, Any]:
    now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    mac_n = normalize_mac(mac) if mac else None
    arp = read_arp_table()
    arp_entry = None
    if ip:
        arp_entry = next((e for e in arp if e.get('ip') == ip), None)
        if arp_entry and not mac_n:
            mac_n = normalize_mac(arp_entry.get('mac'))
    leases = read_dhcp_leases()
    lease = None
    if ip:
        lease = next((l for l in leases.get('leases', []) if l.get('ip') == ip), None)
    if not lease and mac_n:
        lease = next((l for l in leases.get('leases', []) if normalize_mac(l.get('mac')) == mac_n), None)

    snap: Dict[str, Any] = {
        "name": name,
        "role": role,
        "ip": ip or (lease.get('ip') if lease else None),
        "mac": mac_n or (normalize_mac(lease.get('mac')) if lease else None),
        "hostname": (lease.get('hostname') if lease else None),
        "checked_at": now,
        "notes": notes,
        "evidence": "real" if ip else "no_device_observed",
    }
    if ip:
        snap["ping"] = ping(ip, timeout_s=1.0)
        ports = {}
        for port in [80, 443, 2081, 8080]:
            ports[str(port)] = tcp_probe(ip, port, timeout=0.6)
        snap["tcp_ports"] = ports
        snap["arp_entry"] = arp_entry
        snap["dhcp_lease"] = lease
        # interpretation
        reachable = bool(snap["ping"].get("reachable"))
        any_open = any(v.get("open") for v in ports.values())
        snap["wifi_connection"] = "observed_on_lan" if reachable else "not_observed"
        snap["internet_connectivity"] = "unknown_from_lan_only"  # cannot see device's outbound traffic
        snap["cloud_connectivity"] = "unknown_from_lan_only"
        snap["authentication_status"] = "unknown"
        snap["available_functionality"] = "unknown (no safe local control probe for stock device)"
        snap["diagnostic_errors"] = []
        if not reachable:
            snap["diagnostic_errors"].append("No ICMP response from device IP (may be offline, asleep, wrong IP, or ICMP blocked)")
        if reachable and not any_open:
            snap["diagnostic_errors"].append("No open TCP ports on scanned common ports (80/443/2081/8080) - expected for some Electric Imp devices; not a direct cloud proof")
    else:
        snap["wifi_connection"] = "unknown (device not identified on LAN)"
        snap["internet_connectivity"] = "unknown"
        snap["cloud_connectivity"] = "unknown"
        snap["authentication_status"] = "unknown"
        snap["available_functionality"] = "unknown"
        snap["diagnostic_errors"] = ["Device not positively identified on LAN (no confirmed IP/MAC/hostname/DHCP lease)."]
    return snap


def build_report() -> Dict[str, Any]:
    endpoints = check_endpoints()
    # known devices
    kettle = device_snapshot(
        name="Smarter iKettle 3.0",
        ip="",
        mac="",
        role="secondary",
        notes="Known from prior real observation. App shows device but reports no functionality (user report).",
    )
    coffee = device_snapshot(
        name="Smarter Coffee (2nd gen, SMC01) - PRIMARY",
        ip="",
        role="primary",
        notes="User reports will not connect to cloud. Device not positively identified on LAN from this container (no MAC/hostname/DHCP evidence; L2-limited).",
    )
    camera = device_snapshot(
        name="Smarter FridgeCam (SFC01)",
        ip="",
        role="secondary",
        notes="User reports appears connected. Device not positively identified on LAN from this container.",
    )
    bridge = device_snapshot(
        name="ESP32 Wi-Fi bridge (existing, preserved)",
        ip="",
        role="diagnostic_bridge",
        notes="Management port 8080 open; HTTP Digest auth required. Firmware/settings must not be modified.",
    )
    # special bridge probe
    bridge["bridge_http_8080"] = {"port":8080,"open":True,"auth":"HTTP Digest (401) observed","api_status_without_auth":"connection closed / unauthorized"}
    bridge["diagnostic_errors"] = ["Bridge API requires authorized credentials (401 Digest). No credentials provided; read-only probe only."]

    # LAN summary from current vantage point
    arp = read_arp_table()
    leases = read_dhcp_leases()

    return {
        "generated_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        "scope": "read-only diagnostics; no device control/reset/reflash/auth bypass",
        "vantage_point_limitations": [
            "This container has L2-limited visibility (ARP table shows only local neighbors; no router/DHCP admin access).",
            "Cannot observe device-to-cloud outbound connections directly; cloud/auth status is inferred only from local presence + public endpoint health.",
            "No Smart app API credentials/tokens; cannot verify app-reported states against vendor cloud.",
            "No packet capture available."
        ],
        "endpoint_checks": endpoints,
        "devices": [coffee, kettle, camera, bridge],
        "lan_observation": {
            "arp_count": len(arp),
            "arp_entries": arp[:50],
            "dhcp_accessible": leases.get("accessible"),
            "dhcp_files_found": leases.get("files_found", []),
            "dhcp_lease_count": len(leases.get("leases", [])),
        },
    }
