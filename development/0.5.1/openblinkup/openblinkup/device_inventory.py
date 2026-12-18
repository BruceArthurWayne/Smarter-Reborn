"""Device inventory (known/observed only). No secrets."""
from __future__ import annotations

# Verified/known identifiers only. Unknown fields are None.
INVENTORY = [
    {
        "id": "coffee-smc01",
        "name": "Smarter Coffee Machine (2nd gen, SMC01)",
        "role": "primary",
        "known_ip": None,
        "known_mac": None,
        "model": "SMC01 (reported/project context)",
        "generation": "2nd gen (reported, not hardware-verified this session)",
        "firmware_version": None,
        "electric_imp_module": "imp-based (model family; exact module not verified)",
        "notes": "Primary target. User reports not connecting to cloud and now not discovered on the network at all (reported green flash). Not positively identified on LAN from this container. Provisioning diagnostic procedure: docs/PROVISIONING-DIAGNOSTIC-SMC01.md."
    },
    {
        "id": "kettle-smket01",
        "name": "Smarter iKettle 3.0 (SMKET01)",
        "role": "secondary",
        "known_ip": None,
        "known_mac": None,
        "model": "SMKET01",
        "generation": "iKettle 3.0 (project context/prior observation)",
        "firmware_version": None,
        "electric_imp_module": "imp-based (exact module not verified)",
        "notes": "Appears in app but no functionality (user report). LAN presence observed by ICMP; no local control ports found."
    },
    {
        "id": "fridgecam-sfc01",
        "name": "Smarter FridgeCam (SFC01)",
        "role": "secondary",
        "known_ip": None,
        "known_mac": None,
        "model": "SFC01 (reported/project context)",
        "generation": "FridgeCam (reported, not hardware-verified this session)",
        "firmware_version": None,
        "electric_imp_module": "imp-based (exact module not verified)",
        "notes": "Appears connected (user report). Not positively identified on LAN from this container."
    },
    {
        "id": "esp32-bridge",
        "name": "ESP32 Wi-Fi bridge (existing, preserved)",
        "role": "infrastructure",
        "known_ip": None,
        "known_mac": None,
        "model": "ESP32 bridge (user-provided)",
        "generation": None,
        "firmware_version": None,
        "electric_imp_module": None,
        "notes": "Management port 8080 open; HTTP Digest auth required. Firmware/settings must not be modified."
    },
]
