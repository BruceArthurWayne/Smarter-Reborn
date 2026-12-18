from custom_components.smarter_reborn.diagnostics import _redact


def test_redact_secrets():
    obj = {"password": "x", "nested": {"token": "y", "ok": 1}}
    out = _redact(obj)
    assert out["password"] == "**REDACTED**"
    assert out["nested"]["token"] == "**REDACTED**"
    assert out["nested"]["ok"] == 1
