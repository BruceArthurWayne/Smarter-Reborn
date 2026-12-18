import asyncio
from custom_components.smarter_reborn.local import LocalNetworkAdapter


def test_local_adapter_handles_empty():
    res = asyncio.run(LocalNetworkAdapter().probe_ips([]))
    assert res['available'] is True
    assert 'by_ip' in res
