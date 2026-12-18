from pathlib import Path

def test_config_flow_has_user_step():
    src = (Path(__file__).resolve().parents[1] / 'custom_components/smarter_reborn/config_flow.py').read_text()
    assert 'async_step_user' in src
    assert 'SmarterRebornConfigFlow' in src
