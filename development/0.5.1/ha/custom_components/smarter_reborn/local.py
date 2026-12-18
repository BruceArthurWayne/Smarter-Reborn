"""Local network adapter (read-only)."""
from __future__ import annotations
from typing import Any

from .discovery import scan_known_hosts


class LocalNetworkAdapter:
    name = "local_network"

    async def probe_ips(self, ips: list[str]) -> dict[str, Any]:
        data = await scan_known_hosts([ip for ip in ips if ip])
        by_ip = {r.get("ip"): r for r in data.get("results", [])}
        return {"available": True, "status": "verified" if by_ip else "unknown", "data": data, "by_ip": by_ip}
