"""Pure sample generators. These values do not model actual device protocols."""
from dataclasses import dataclass
from typing import Callable
import json
import time


@dataclass(frozen=True)
class Appliance:
    slug: str
    sample: Callable[[int], dict]


def kettle(step):
    return {"water_c": 20 + step % 4, "on_base": step % 6 != 5}


def coffee(step):
    return {"cups_available": 1 + step % 8, "carafe_present": step % 5 != 4}


def fridgecam(step):
    return {"battery_pct": 98 - step % 20, "frame_count": step}


FLEET = (Appliance("kettle", kettle), Appliance("coffee", coffee),
         Appliance("fridgecam", fridgecam))


def snapshot(step, fleet=FLEET):
    if type(step) is not int or step < 0:
        raise ValueError("Expected a non-negative step")
    readings = {device.slug: device.sample(step) for device in fleet}
    if len(readings) != len(fleet):
        raise ValueError("Duplicate appliance identifier")
    return json.dumps({"version": 1, "simulated": True, "sent": int(time.time()),
                       "devices": readings}, separators=(",", ":"), allow_nan=False)
