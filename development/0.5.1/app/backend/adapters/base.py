from typing import Any, Dict, List, Optional


class DeviceAdapter:
    """Base adapter interface. Adapters must be honest about capabilities."""

    adapter_type: str = "base"
    display_name: str = "Base"
    supported_models: List[str] = []
    # Capabilities are strictly verified; default none.
    capabilities: Dict[str, bool] = {
        "local_discovery": False,
        "availability_monitoring": False,
        "local_control": False,
        "telemetry": False,
        "mqtt_publish": False,
    }

    def identify(self, *, ip: Optional[str], mac: Optional[str], ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        """Return device metadata if this adapter recognizes the evidence. No active control."""
        return None

    def probe(self, ip: str) -> Dict[str, Any]:
        """Non-invasive probe. Must not send control commands or payloads that trigger actions."""
        return {"adapter": self.adapter_type, "ip": ip, "notes": "No probe implemented"}

    def safe_actions(self) -> List[str]:
        return []

    def mqtt_entities(self, device: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Return HA MQTT discovery entity descriptions (verified only)."""
        return []
