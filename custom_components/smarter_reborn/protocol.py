"""Standalone wire contract for the Home Assistant component."""
import json
import time

TOPIC = "smarter_reborn/simulation/v1/state"
TTL = 60
# device, metric, upper bound (None denotes a boolean)
FIELDS = (("kettle", "water_c", 100), ("kettle", "on_base", None),
          ("coffee", "cups_available", 12), ("coffee", "carafe_present", None),
          ("fridgecam", "battery_pct", 100), ("fridgecam", "frame_count", 2**31 - 1))


def decode(payload):
    if not isinstance(payload, (str, bytes)) or len(payload) > 4096:
        return None
    try:
        data = json.loads(payload)
        if (type(data["version"]) is not int or data["version"] != 1
                or data["simulated"] is not True or type(data["sent"]) is not int
                or not -5 <= time.time() - data["sent"] < TTL):
            return None
        for device, key, maximum in FIELDS:
            value = data["devices"][device][key]
            if maximum is None:
                if type(value) is not bool:
                    return None
            elif type(value) is not int or not 0 <= value <= maximum:
                return None
        return data
    except (KeyError, TypeError, ValueError, RecursionError):
        return None
