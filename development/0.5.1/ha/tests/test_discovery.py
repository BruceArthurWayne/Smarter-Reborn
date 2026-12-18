import asyncio
from custom_components.smarter_reborn.discovery import _normalize_mac


def test_normalize_mac():
    compact = '02' + '00' * 4 + '01'
    formatted = ':'.join(compact[i:i+2] for i in range(0,12,2))
    assert _normalize_mac(compact) == _normalize_mac(formatted)
    assert _normalize_mac(formatted) is not None
    assert _normalize_mac(None) is None
