"""Read-only local discovery (ping/arp/tcp connect probes only)."""
from __future__ import annotations

import asyncio
import ipaddress
import platform
import re
import socket
import time
from typing import Any

OUI_ELECTRIC_IMP = "0C:2A:69"  # known OUI observed for Smarter/Electric Imp devices (not exclusive)


def _normalize_mac(mac: str | None) -> str | None:
    if not mac:
        return None
    m = mac.strip().upper().replace("-", ":")
    if re.fullmatch(r"[0-9A-F]{12}", m):
        m = ":".join(m[i:i+2] for i in range(0, 12, 2))
    return m if re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", m) else mac.upper()


async def ping_host(ip: str, timeout_s: float = 1.0) -> dict[str, Any]:
    is_windows = platform.system().lower() == "windows"
    cmd = ["ping", "-n", "1", "-w", str(int(timeout_s * 1000)), ip] if is_windows else ["ping", "-c", "1", "-W", str(max(1, int(timeout_s))), ip]
    t0 = time.monotonic()
    try:
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_s + 2)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
        if proc.returncode not in (0,1) or stderr.strip():
            return {"reachable":None, "error":"ICMP unavailable"}
        ms = round((time.monotonic() - t0) * 1000, 2)
        out = stdout.decode(errors="ignore")
        m = re.search(r"time[=<]([0-9.]+)\s*ms", out)
        latency = float(m.group(1)) if m else ms
        return {"ip": ip, "reachable": proc.returncode == 0, "latency_ms": latency if proc.returncode == 0 else None}
    except (OSError,TimeoutError):
        return {"reachable": None, "error":"ICMP unavailable"}


async def tcp_probe(ip: str, port: int, timeout_s: float = 0.6) -> dict[str, Any]:
    t0 = time.monotonic()
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout=timeout_s)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        return {"ip": ip, "port": port, "open": True, "latency_ms": round((time.monotonic() - t0) * 1000, 2)}
    except Exception as e:
        return {"ip": ip, "port": port, "open": False, "error": str(e)[:120]}


def read_arp_table() -> list[dict[str, Any]]:
    entries = []
    path = "/proc/net/arp"
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
        for line in lines[1:]:
            parts = line.split()
            if len(parts) >= 6:
                ip, _hw, _flags, mac, _mask, dev = parts[:6]
                if mac != ':'.join(['00'] * 6):
                    entries.append({"ip": ip, "mac": _normalize_mac(mac), "dev": dev, "state": "present"})
    except Exception:
        pass
    return entries


async def scan_known_hosts(ips: list[str], ports: list[int] | None = None) -> dict[str, Any]:
    ports = ports or [80, 443, 2081, 8080]
    results = []
    arp = read_arp_table()
    arp_by_ip = {e["ip"]: e for e in arp if e.get("ip")}
    for ip in ips:
        try:
            ipaddress.ip_address(ip)
        except Exception:
            continue
        pr = await ping_host(ip)
        row: dict[str, Any] = {"ip": ip, "ping": pr}
        row["arp"] = arp_by_ip.get(ip)
        row["ports"] = []
        if pr.get("reachable"):
            row["ports"] = await asyncio.gather(*[tcp_probe(ip, p) for p in ports])
        results.append(row)
    return {"scanned_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "results": results, "arp_entries": arp[:200]}
