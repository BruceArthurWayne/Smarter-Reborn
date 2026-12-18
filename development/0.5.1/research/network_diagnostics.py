"""
Network diagnostics for Smarter Reborn BlinkUp module.

Read-only / passive:
- Reverse DNS hostname lookup (best-effort)
- DHCP lease file discovery (best-effort; only reads common local lease files if present)
- ARP snapshot diffing for "newly seen" devices (LAN-observed)
- Connectivity/DNS/DHCP/cloud failure classification heuristics

No device control. No resets. No credentials stored.
"""
from __future__ import annotations

import os
import socket
import time
import glob
from typing import Any, Dict, List, Optional

from discovery import ping, tcp_probe, read_arp_table, normalize_mac


LEASE_PATH_CANDIDATES = [
    "/var/lib/misc/dnsmasq.leases",
    "/var/lib/dnsmasq/dnsmasq.leases",
    "/tmp/dnsmasq.leases",
    "/var/lib/dhcp/dhcpd.leases",
    "/var/lib/NetworkManager/dnsmasq-*.leases",
    "/run/dnsmasq.leases",
    "/config/dnsmasq.leases",  # common container mount
    "/data/dnsmasq.leases",
]


def resolve_hostname(ip: str, timeout: float = 0.4) -> Optional[str]:
    try:
        old = socket.getdefaulttimeout()
        socket.setdefaulttimeout(timeout)
        try:
            name, _, _ = socket.gethostbyaddr(ip)
            return name.rstrip(".") if name else None
        finally:
            socket.setdefaulttimeout(old)
    except Exception:
        return None


def _read_dnsmasq_leases(path: str) -> List[Dict[str, Any]]:
    # format: <expiry> <mac> <ip> <hostname> <clientid>
    out = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) < 4:
                    continue
                expiry, mac, ip, hostname = parts[0], parts[1], parts[2], parts[3]
                out.append({
                    "source": path,
                    "format": "dnsmasq",
                    "expiry_epoch": int(expiry) if expiry.isdigit() else None,
                    "mac": normalize_mac(mac),
                    "ip": ip,
                    "hostname": None if hostname == "*" else hostname,
                    "client_id": parts[4] if len(parts) > 4 else None,
                })
    except Exception:
        return []
    return out


def read_dhcp_leases() -> Dict[str, Any]:
    found_files = []
    leases: List[Dict[str, Any]] = []
    for pat in LEASE_PATH_CANDIDATES:
        matches = glob.glob(pat) if any(ch in pat for ch in "*?[") else ([pat] if os.path.exists(pat) else [])
        for path in matches:
            found_files.append(path)
            if "dnsmasq" in os.path.basename(path) or path.endswith(".leases"):
                leases.extend(_read_dnsmasq_leases(path))
    # dedupe by ip+mac+hostname
    seen = set()
    uniq = []
    for l in leases:
        k = (l.get("ip"), l.get("mac"), l.get("hostname"), l.get("source"))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(l)
    return {
        "accessible": len(found_files) > 0,
        "files_found": found_files,
        "leases": uniq,
        "note": "DHCP lease visibility depends on running on the DHCP server host or having lease files mounted. No router credentials used.",
    }


def enrich_hosts_with_names(hosts: List[Dict[str, Any]], leases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    lease_by_ip = {l.get("ip"): l for l in leases if l.get("ip")}
    lease_by_mac = {normalize_mac(l.get("mac", "")): l for l in leases if l.get("mac")}
    out = []
    for h in hosts:
        ip = h.get("ip")
        mac = normalize_mac(h.get("mac")) if h.get("mac") else None
        lease = lease_by_ip.get(ip) or (lease_by_mac.get(mac) if mac else None)
        hostname = (lease or {}).get("hostname")
        if not hostname and ip:
            hostname = resolve_hostname(ip)
        item = dict(h)
        item["hostname"] = hostname
        item["dhcp_lease"] = lease
        if mac:
            item["mac"] = mac
        out.append(item)
    return out


def diff_arp(previous: List[Dict[str, Any]], current: List[Dict[str, Any]]) -> Dict[str, Any]:
    prev_by_ip = {e.get("ip"): e for e in previous if e.get("ip")}
    cur_by_ip = {e.get("ip"): e for e in current if e.get("ip")}
    prev_ips = set(prev_by_ip.keys())
    cur_ips = set(cur_by_ip.keys())
    added = sorted(list(cur_ips - prev_ips))
    removed = sorted(list(prev_ips - cur_ips))
    changed = []
    for ip in sorted(list(prev_ips & cur_ips)):
        p, c = prev_by_ip[ip], cur_by_ip[ip]
        if normalize_mac(p.get("mac", "")) != normalize_mac(c.get("mac", "")) or (p.get("state") != c.get("state")):
            changed.append({"ip": ip, "before": p, "after": c})
    return {"added_ips": added, "removed_ips": removed, "changed": changed}


def classify_connection_issue(target_ip: str, *, dns_host: str = "smarter.am") -> Dict[str, Any]:
    """Heuristic diagnosis. Passive checks only (no device control)."""
    checks: Dict[str, Any] = {"target_ip": target_ip, "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    # local network/DHCP-ish indicators
    gw = None
    try:
        with open('/proc/net/route', 'r') as f:
            for line in f.readlines()[1:]:
                parts = line.strip().split()
                if len(parts) >= 3 and parts[1] == '00000000':
                    gw_hex = parts[2]
                    gw = '.'.join(str(int(gw_hex[i:i+2], 16)) for i in (6, 4, 2, 0))
                    break
    except Exception:
        gw = None
    checks["default_gateway"] = gw
    checks["gateway_ping"] = ping(gw, timeout_s=1.0) if gw else None

    # DNS check
    dns = {"host": dns_host}
    try:
        infos = socket.getaddrinfo(dns_host, 443, proto=socket.IPPROTO_TCP)
        dns["ok"] = True
        dns["addresses"] = sorted({i[4][0] for i in infos if i and i[4]})[:5]
    except Exception as e:
        dns["ok"] = False
        dns["error"] = str(e)[:200]
    checks["dns"] = dns

    # target checks
    checks["target_ping"] = ping(target_ip, timeout_s=1.0)
    checks["target_arp"] = next((e for e in read_arp_table() if e.get("ip") == target_ip), None)
    checks["target_tcp_443"] = tcp_probe(target_ip, 443, timeout=0.6)
    checks["target_tcp_2081"] = tcp_probe(target_ip, 2081, timeout=0.6)

    # cloud reachability (public endpoints)
    cloud = {}
    try:
        cloud["smarter_live_signin_dns"] = bool(socket.getaddrinfo("smarter-live.appspot.com", 443))
    except Exception as e:
        cloud["smarter_live_signin_dns"] = False
        cloud["smarter_live_signin_dns_error"] = str(e)[:200]
    try:
        cloud["electricimp_status_dns"] = bool(socket.getaddrinfo("status.electricimp.com", 443))
    except Exception as e:
        cloud["electricimp_status_dns"] = False
        cloud["electricimp_status_dns_error"] = str(e)[:200]
    checks["cloud_dns"] = cloud

    issues = []
    evidence = []
    if checks["gateway_ping"] and not checks["gateway_ping"].get("reachable"):
        issues.append({"type": "wifi_or_lan", "confidence": "medium", "message": "Default gateway not reachable by ICMP; local Wi-Fi/LAN connectivity may be impaired."})
    if not dns.get("ok"):
        issues.append({"type": "dns", "confidence": "medium", "message": "DNS resolution failed from this host; device cloud connection may also fail if DNS is broken on the same network."})
    if not checks["target_ping"].get("reachable"):
        if checks.get("target_arp"):
            issues.append({"type": "device_offline_or_ip_changed", "confidence": "medium", "message": "Target has ARP entry but no ICMP reply; device may be asleep/offline/firewalled or IP changed."})
        else:
            issues.append({"type": "dhcp_or_power_or_wifi", "confidence": "low", "message": "Target not reachable and no ARP entry seen; device may be offline, unpowered, on wrong Wi-Fi, or using a different IP."})
    else:
        evidence.append("Target responds to ICMP (on LAN).")

    # DHCP heuristic
    leases = read_dhcp_leases()
    checks["dhcp_leases_accessible"] = leases.get("accessible")
    checks["dhcp_lease_for_target"] = next((l for l in leases.get("leases", []) if l.get("ip") == target_ip), None)
    if leases.get("accessible") and not checks["dhcp_lease_for_target"]:
        issues.append({"type": "dhcp", "confidence": "low", "message": "No DHCP lease found for target IP in accessible lease files (may be static IP, different DHCP server, or stale target IP)."})
    elif checks["dhcp_lease_for_target"]:
        evidence.append("DHCP lease found for target IP.")

    # Cloud heuristic (cannot observe device-side cloud state)
    if checks["target_ping"].get("reachable"):
        issues.append({"type": "cloud_connection_unknown", "confidence": "low", "message": "Device is on LAN, but stock Electric Imp cloud connectivity cannot be confirmed from LAN-only probes. Use LED status + official app for cloud-side diagnosis."})
    checks["issues"] = issues
    checks["evidence"] = evidence
    checks["limitations"] = [
        "LAN-only diagnostics cannot see the device's internal Wi-Fi/DNS/cloud state on stock Electric Imp firmware.",
        "ICMP may be blocked by some networks; unreachable ping is not definitive proof of offline device.",
        "DHCP lease files are only visible when this app runs on/with access to the DHCP server host.",
    ]
    return checks
