"""Diagnostics helpers for OpenBlinkUp (passive, local).

- Poll ESP32 Wi-Fi bridge status (read-only HTTP GET)
- Monitor local ARP/DHCP lease observations for a target IP/MAC
- DNS resolution checks from this host

No credentials. No device control.
"""
from __future__ import annotations

import json
import socket
import time
import urllib.request
from typing import Any, Dict, List, Optional

# import from smarter-reborn if present on path; else minimal local helpers
try:
    from discovery import read_arp_table, ping, tcp_probe, normalize_mac
except Exception:
    read_arp_table = lambda: []  # type: ignore
    def ping(ip, timeout_s=1.0): return {"ip": ip, "reachable": False, "error": "discovery module unavailable"}
    def tcp_probe(ip, port, timeout=0.6): return {"ip": ip, "port": port, "open": False, "error": "discovery module unavailable"}
    def normalize_mac(m): return (m or '').upper()


def fetch_json(url: str, timeout: float = 3.0) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "OpenBlinkUp/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def get_esp32_bridge_status(base_url: str = "") -> Dict[str, Any]:
    """Read-only bridge status probe.
    - Tries /api/status first (known on some configs).
    - If unauth/closed, reports 401/connection evidence without credentials.
    """
    base = base_url.rstrip("/")
    url = base + "/api/status"
    try:
        data = fetch_json(url)
        return {"ok": True, "url": url, "data": data}
    except Exception as e:
        # fallback: detect auth challenge on root
        root = base + "/"
        try:
            req = urllib.request.Request(root, headers={"User-Agent":"OpenBlinkUp/0.1"})
            urllib.request.urlopen(req, timeout=3)
            return {"ok": True, "url": root, "data": {"note":"root reachable"}}
        except Exception as e2:
            msg = str(e2)[:300]
            auth = None
            try:
                if hasattr(e2, 'headers') and e2.headers:
                    auth = e2.headers.get('WWW-Authenticate')
            except Exception:
                pass
            return {"ok": False, "url": url, "error": str(e)[:300], "root_probe": {"url": root, "error": msg, "www_authenticate": auth}}



def dns_check(hosts: List[str]) -> List[Dict[str, Any]]:
    out = []
    for host in hosts:
        row = {"host": host}
        try:
            infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
            row["ok"] = True
            row["addresses"] = sorted({i[4][0] for i in infos if i and i[4]})[:6]
        except Exception as e:
            row["ok"] = False
            row["error"] = str(e)[:200]
        out.append(row)
    return out


def snapshot_network(target_ip: str = "") -> Dict[str, Any]:
    arp = read_arp_table()
    target = None
    if target_ip:
        target = next((e for e in arp if e.get("ip") == target_ip), None)
    return {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "arp_count": len(arp),
        "arp_entries": arp[:500],
        "target_ip": target_ip or None,
        "target_arp": target,
        "target_ping": ping(target_ip, timeout_s=1.0) if target_ip else None,
    }
