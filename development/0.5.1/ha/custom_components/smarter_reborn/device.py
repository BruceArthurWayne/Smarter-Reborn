"""Device capability/model for Smarter Reborn (no control commands)."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class DeviceState:
    device_id: str
    name: str
    model: str
    role: str
    ip: Optional[str] = None
    mac: Optional[str] = None
    wifi_status: str = "unknown"           # verified/partial/failed/unknown
    internet_status: str = "unknown"
    cloud_status: str = "unknown"
    auth_status: str = "unknown"
    firmware: Optional[str] = None
    last_seen: Optional[str] = None
    last_communication: Optional[str] = None
    capabilities: list[str] = field(default_factory=list)
    diagnostic_errors: list[str] = field(default_factory=list)
    evidence: str = "unknown"               # real/mock/unknown
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "name": self.name,
            "model": self.model,
            "role": self.role,
            "ip": self.ip,
            "mac": self.mac,
            "wifi_status": self.wifi_status,
            "internet_status": self.internet_status,
            "cloud_status": self.cloud_status,
            "auth_status": self.auth_status,
            "firmware": self.firmware,
            "last_seen": self.last_seen,
            "last_communication": self.last_communication,
            "capabilities": self.capabilities,
            "diagnostic_errors": self.diagnostic_errors,
            "evidence": self.evidence,
            "extra": self.extra,
        }
