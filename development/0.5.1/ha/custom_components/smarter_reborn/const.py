"""Constants for Smarter Reborn."""
DOMAIN = "smarter_reborn"
DEFAULT_SCAN_INTERVAL = 30

CONF_ROUTER_HOST = "router_host"
CONF_ROUTER_USERNAME = "router_username"
CONF_ROUTER_PASSWORD = "router_password"
CONF_BRIDGE_HOST = "bridge_host"
CONF_BRIDGE_PORT = "bridge_port"
CONF_BRIDGE_USERNAME = "bridge_username"
CONF_BRIDGE_PASSWORD = "bridge_password"
CONF_MQTT_HOST = "mqtt_host"
CONF_MQTT_PORT = "mqtt_port"
CONF_MQTT_USERNAME = "mqtt_username"
CONF_MQTT_PASSWORD = "mqtt_password"
CONF_SMARTER_EMAIL = "smarter_email"
CONF_SMARTER_PASSWORD = "smarter_password"
CONF_ENABLE_EXPERIMENTAL = "enable_experimental"

# Known targets (user-provided / previously observed)
KNOWN_TARGETS = {
    "coffee_smc01": {"name": "Smarter Coffee V2 (SMC01)", "role": "primary", "ip": None, "mac": None},
    "kettle_smket01": {"name": "Smarter iKettle V3 (SMKET01)", "role": "secondary", "ip": None, "mac": None},
    "fridgecam_sfc01": {"name": "Smarter FridgeCam (SFC01)", "role": "secondary", "ip": None, "mac": None},
}

STATUS_VERIFIED = "verified"
STATUS_PARTIAL = "partial"
STATUS_FAILED = "failed"
STATUS_UNKNOWN = "unknown"
STATUS_EXPERIMENTAL = "experimental"
