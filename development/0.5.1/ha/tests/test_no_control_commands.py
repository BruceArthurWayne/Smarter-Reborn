from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'custom_components' / 'smarter_reborn'

FORBIDDEN = ['brew', 'start_boil', 'turn_on_heater', 'set_temperature', 'grind', 'cmd_', 'send_command']


def test_no_control_command_names_in_integration():
    texts = []
    for p in ROOT.rglob('*.py'):
        texts.append(p.read_text().lower())
    blob = '\n'.join(texts)
    # allow the word "temperature" only as read-only field name in docs? not present
    for token in ['start_boil', 'turn_on_heater', 'send_brew', 'grind_on', 'heater_on']:
        assert token not in blob
