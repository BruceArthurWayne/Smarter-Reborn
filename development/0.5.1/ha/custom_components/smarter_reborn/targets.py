"""Validate only user-selected LAN targets; do not accept hostnames or URLs."""
from ipaddress import IPv4Address, IPv4Network
from .const import KNOWN_TARGETS

NETWORKS = tuple(map(IPv4Network, ("10.0.0.0/8",
                                  "172.16.0.0/12", "192.168.0.0/16")))


def validate(data):
    output = {}
    for key in KNOWN_TARGETS:
        value = data.get(key, "").strip()
        if not value:
            continue
        address = IPv4Address(value)
        if not any(address in network for network in NETWORKS) or value in output.values():
            raise ValueError
        output[key] = value
    return output
