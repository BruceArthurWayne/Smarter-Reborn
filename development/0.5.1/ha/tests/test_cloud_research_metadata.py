import asyncio
from custom_components.smarter_reborn.cloud import CloudAdapter, FirebaseAdapter
from custom_components.smarter_reborn.device import DeviceState


def test_cloud_adapters_report_unverified():
    d = DeviceState(device_id='coffee_smc01', name='Coffee', model='SMC01', role='primary')
    c = asyncio.run(CloudAdapter().probe(d))
    f = asyncio.run(FirebaseAdapter().probe(d))
    assert c['status'] == 'unknown'
    assert c['smarter_client_pypi']['pypi_available'] is True
    assert c['smarter_client_pypi']['coffee_v2_support'] is False
    assert f['model_supported_by_smarter_client_0_2_4'] is False
