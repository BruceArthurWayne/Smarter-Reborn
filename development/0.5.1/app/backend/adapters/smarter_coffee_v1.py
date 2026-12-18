from typing import Any, Dict, List, Optional

from .base import DeviceAdapter


class SmarterCoffeeV1Adapter(DeviceAdapter):
    adapter_type = "smarter_coffee_v1"
    display_name = "Smarter Coffee 1st Gen (WiFi, port 2081)"
    supported_models = ["Smarter Coffee 1st Gen"]
    capabilities = {
        "local_discovery": True,      # port 2081 fingerprint possible
        "availability_monitoring": True,
        "local_control": False,       # protocol known but not enabled by default; requires explicit safe implementation
        "telemetry": False,
        "mqtt_publish": True,         # availability only for now
    }

    def identify(self, *, ip: Optional[str], mac: Optional[str], ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        ports = ports or []
        # Port 2081 is a strong hint for Smarter Coffee 1st gen / iKettle 2.0 family.
        # We do NOT claim certainty without more evidence.
        if 2081 in ports:
            return {
                "device_id": f"smarter-port2081-{(mac or ip or 'unknown').replace(':','').lower()}",
                "name": "Smarter device (port 2081 detected)",
                "model": "Possible Smarter Coffee 1st Gen / iKettle 2.0 family",
                "manufacturer": "Smarter",
                "ip": ip,
                "mac": mac.upper() if mac else None,
                "protocol": "Smarter binary TCP/UDP protocol on port 2081 (legacy, documented for Coffee 1st gen/iKettle 2.0)",
                "notes": "Port 2081 detected by TCP connect probe (no payload). Model not confirmed. Do not send commands automatically.",
                "confidence": "low",
                "evidence": "TCP port 2081 open (connect probe only)",
            }
        return None

    def probe(self, ip: str) -> Dict[str, Any]:
        return {
            "adapter": self.adapter_type,
            "ip": ip,
            "safe_probe": "tcp_connect port 2081 only (no payload)",
            "notes": "Known legacy protocol exists, but command sending is disabled pending explicit safe verification.",
        }
