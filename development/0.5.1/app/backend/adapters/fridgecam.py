from typing import Any, Dict, List, Optional

from .base import DeviceAdapter


class FridgeCamAdapter(DeviceAdapter):
    adapter_type = "fridgecam"
    display_name = "Smarter FridgeCam (SFC01, Electric Imp / cloud)"
    supported_models = ["SFC01"]
    capabilities = {
        "local_discovery": True,      # by manual MAC/IP only
        "availability_monitoring": True,
        "local_control": False,
        "telemetry": False,
        "mqtt_publish": True,         # availability only
    }

    def identify(self, *, ip: Optional[str], mac: Optional[str], ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        # No safe automatic fingerprint. User must add device with MAC/model.
        return None

    def probe(self, ip: str) -> Dict[str, Any]:
        return {
            "adapter": self.adapter_type,
            "ip": ip,
            "safe_probe": "icmp_ping + arp only",
            "notes": "FridgeCam is cloud-oriented (Electric Imp). No verified safe local control/telemetry API.",
        }
