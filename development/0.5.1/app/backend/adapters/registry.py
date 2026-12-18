from typing import Any, Dict, List, Optional

from .ikettle_v3 import IKettleV3Adapter
from .smarter_coffee_v1 import SmarterCoffeeV1Adapter
from .smarter_coffee_v2 import SmarterCoffeeV2Adapter
from .fridgecam import FridgeCamAdapter


ADAPTERS = [
    IKettleV3Adapter(),
    SmarterCoffeeV1Adapter(),
    SmarterCoffeeV2Adapter(),
    FridgeCamAdapter(),
]


def get_adapters() -> List[Any]:
    return ADAPTERS


def identify(*, ip: Optional[str] = None, mac: Optional[str] = None, ports: Optional[List[int]] = None, banners: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    for adapter in ADAPTERS:
        result = adapter.identify(ip=ip, mac=mac, ports=ports, banners=banners)
        if result:
            result["adapter_type"] = adapter.adapter_type
            result["capabilities"] = adapter.capabilities
            return result
    return None


def adapter_by_type(adapter_type: str):
    for a in ADAPTERS:
        if a.adapter_type == adapter_type:
            return a
    return None
