from typing import Any, Dict, List, Optional

from .base import DeviceAdapter


from discovery import KNOWN_MACS


class IKettleV3Adapter(DeviceAdapter):
    adapter_type = "ikettle_v3"
    display_name = "Smarter iKettle 3.0 (SMKET01, Electric Imp)"
    supported_models = ["SMKET01"]
    capabilities = {
        "local_discovery": True,      # via ARP/ping/MAC match
        "availability_monitoring": True,
        "local_control": False,       # not verified/safe on stock firmware
        "telemetry": False,           # not verified on stock firmware
        "mqtt_publish": True,         # availability only
    }

    def identify(self, *, ip: Optional[str], mac: Optional[str], ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        if mac:
            m = mac.upper()
            if m in KNOWN_MACS:
                meta = dict(KNOWN_MACS[m])
                meta["ip"] = ip
                meta["mac"] = m
                meta["confidence"] = "high"
                meta["evidence"] = "Exact MAC match (user-verified appliance)"
                return meta
        # No speculative identification by IP alone.
        return None

    def probe(self, ip: str) -> Dict[str, Any]:
        # Real probe is handled by discovery module (ping/arp/tcp-connect no payload).
        return {
            "adapter": self.adapter_type,
            "ip": ip,
            "safe_probe": "icmp_ping + arp + tcp_connect_no_payload",
            "notes": "No local command protocol sent. Stock iKettle 3.0 has no verified local control API.",
        }
