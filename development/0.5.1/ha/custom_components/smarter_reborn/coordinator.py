"""Presence only: never read existing vendor credentials or send appliance commands."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, KNOWN_TARGETS
from .device import DeviceState
from .discovery import ping_host
from .targets import validate


class SmarterRebornCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.targets = validate({key:entry.options.get(key,entry.data.get(key)) or ""
                                 for key in KNOWN_TARGETS})
        self.last_reply = {}
        super().__init__(hass, logging.getLogger(__name__), name=DOMAIN,
                         update_interval=timedelta(seconds=max(15,int(entry.options.get(
                             "scan_interval",DEFAULT_SCAN_INTERVAL)))))

    async def _async_update_data(self):
        replies = dict(zip(self.targets,await asyncio.gather(
            *(ping_host(host) for host in self.targets.values()))))
        devices = {}
        for key,meta in KNOWN_TARGETS.items():
            result = replies.get(key,{})
            ok = result.get("reachable") if not result.get("error") else None
            if ok is True:
                self.last_reply[key] = datetime.now(timezone.utc).isoformat()
            devices[key] = DeviceState(
                device_id=key,name=meta["name"],model=key.upper(),role=meta["role"],
                wifi_status={True:"verified",False:"failed"}.get(ok,"unknown"),
                last_seen=self.last_reply.get(key),
                capabilities=["local_ping_presence"] if key in self.targets else [],
                evidence="address only" if ok is True else "unknown")
        return {"devices":devices}
