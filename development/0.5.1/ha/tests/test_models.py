from custom_components.smarter_reborn.device import DeviceState


def test_device_state_as_dict():
    d = DeviceState(device_id='kettle', name='Kettle', model='SMKET01', role='secondary', ip='example.invalid')
    out = d.as_dict()
    assert out['ip'] == 'example.invalid'
    assert out['wifi_status'] == 'unknown'
    assert out['diagnostic_errors'] == []
