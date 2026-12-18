"""Read-only device projection and stateless examples. No transport imports."""
from datetime import datetime, timezone
from enum import Enum
from evidence import mac_key, confidence


class State(str, Enum):
    CONNECTED = "Connected"
    DISCONNECTED = "Disconnected"
    DISCOVERED = "Discovered"
    REGISTRATION = "Registration required"
    CLOUD = "Cloud unavailable"
    AUTH = "Authentication failed"
    UNSUPPORTED = "Unsupported"
    SIMULATION = "Simulation mode"


MODELS = {"ikettle": "ikettle_v3", "coffee": "smarter_coffee_v2", "fridgecam": "fridgecam"}


def inventory(rows, scan, max_age=None):
    results = {}
    for key, adapter in MODELS.items():
        candidates = [r for r in rows if r.get("adapter_type") == adapter and r.get("ip")]
        device = candidates[0] if len(candidates)==1 else {}
        probe = next((p for p in scan.get("known_ip_results", [])
                      if device and p.get("ip") == device["ip"]), {})
        expected = device.get("mac")
        matched = bool(mac_key(expected) and mac_key(expected)==mac_key(probe.get("mac")))
        reply = probe.get("ping", {}).get("reachable")
        stale = False
        if probe and max_age is not None:
            try:
                checked = datetime.fromisoformat(scan["scanned_at"].replace("Z","+00:00"))
                stale = not 0 <= (datetime.now(timezone.utc)-checked).total_seconds() <= max_age
            except (KeyError,ValueError,TypeError,AttributeError):
                stale = True
        conflict = bool(expected and probe.get("mac") and not matched)
        rank,reason = confidence(reply=reply,observed=probe.get("mac"),expected=expected,
                                 offline=probe.get("confidence")=="OFFLINE")
        if stale or not probe:
            rank,reason = "UNIDENTIFIED","No current check"
        results[key] = {
            "confidence":rank, "reason":reason,
            "state": State.DISCOVERED if matched and reply and not stale else State.UNSUPPORTED,
            "lan": "Multiple matching records; review privately" if len(candidates)>1
                   else "No address saved" if not device else "Check out of date" if stale
                   else "Hardware address conflict" if conflict
                   else "Probe unavailable" if probe and reply is None
                   else "Awaiting check" if reply is None
                   else "No ping reply" if not reply else "Address replied · identity unverified"
                   if not matched else "Address and hardware match",
            "last_check": scan.get("scanned_at") if probe else None,
            "controls": [], "readings": {},
        }
    return results


def simulate(data):
    kind = data.get("model")
    options = {
        "ikettle": {"target": range(20, 101), "warm": range(0, 31)},
        "coffee": {"cups": range(1, 13), "strength": ("Mild", "Medium", "Strong"),
                   "source": ("Beans", "Ground"), "warm": range(0, 41)},
        "fridgecam": {},
    }
    if not isinstance(kind, str) or kind not in options:
        raise ValueError
    schema = options[kind]
    if set(data) != {"model", *schema}:
        raise ValueError
    for field, allowed in schema.items():
        value = data[field]
        if type(value) is not type(allowed[0]) or value not in allowed:
            raise ValueError
    result = {"state": State.SIMULATION, "model": kind, "settings": data}
    if kind == "ikettle":
        result.update(start="Heating · 20 °C · 1 litre", finish=f"Water ready · {data['target']} °C · 1 litre")
    elif kind == "coffee":
        result.update(start="Brewing · 12 cups of water", finish=f"Brew complete · {12-data['cups']} cups of water left")
    else:
        result.update(start="Door opened", finish="Door closed · Example snapshot · Battery 82% · 4 °C",
                      timestamp=datetime.now(timezone.utc).isoformat())
    if data.get("warm"):
        result["finish"] += f" · Keep warm for {data['warm']} min"
    return result
