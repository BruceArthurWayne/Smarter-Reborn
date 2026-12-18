"""Credential handling (no logging of secrets)."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Credentials:
    smarter_email: str | None = None
    smarter_password: str | None = None
    router_username: str | None = None
    router_password: str | None = None
    bridge_username: str | None = None
    bridge_password: str | None = None
    mqtt_username: str | None = None
    mqtt_password: str | None = None

    def has_smarter(self) -> bool:
        return bool(self.smarter_email and self.smarter_password)

    def has_router(self) -> bool:
        return bool(self.router_password)

    def has_bridge(self) -> bool:
        return bool(self.bridge_password)

    def has_mqtt(self) -> bool:
        return bool(self.mqtt_username or self.mqtt_password)
