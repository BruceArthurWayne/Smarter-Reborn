from typing import Any, Dict, List, Optional

from .base import DeviceAdapter


class SmarterCoffeeV2Adapter(DeviceAdapter):
    adapter_type = "smarter_coffee_v2"
    display_name = "Smarter Coffee 2nd Gen (Electric Imp / cloud)"
    supported_models = ["SMC01 / Smarter Coffee 2nd Gen"]
    capabilities = {
        "local_discovery": True,      # only by MAC/manual ID; no known local control port
        "availability_monitoring": True,
        "local_control": False,
        "telemetry": False,
        "mqtt_publish": True,         # availability only
    }

    def identify(self, *, ip: Optional[str], mac: Optional[str], ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        # No reliable fingerprint without user-provided MAC/model. Do not guess.
        return None

    def probe(self, ip: str) -> Dict[str, Any]:
        return {
            "adapter": self.adapter_type,
            "ip": ip,
            "safe_probe": "icmp_ping + arp only",
            "notes": "Smarter Coffee 2nd Gen uses Electric Imp/BlinkUp cloud model; no verified local control protocol.",
        }
