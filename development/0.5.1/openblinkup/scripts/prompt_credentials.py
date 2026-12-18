#!/usr/bin/env python3
"""Local-only credential prompt (no echo/logging).

Stores credentials in .secrets/credentials.json with chmod 600.
Never prints secret values. Run interactively on a trusted machine.
"""
from __future__ import annotations
import getpass, json, os, stat

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SEC = os.path.join(ROOT, '.secrets')
PATH = os.path.join(SEC, 'credentials.json')

FIELDS = [
    ("router_username", "Linksys router  admin username/email (optional; default admin)", False),
    ("router_password", "Linksys router  admin password (read-only diag; leave blank to skip)", True),
    ("bridge_username", "ESP32 bridge  username (read-only diag; optional; default admin)", False),
    ("bridge_password", "ESP32 bridge  password (read-only diag; optional)", True),
    ("mqtt_username", "MQTT username for  (optional)", False),
    ("mqtt_password", "MQTT password for  (optional)", True),
    ("smarter_account_email", "Smarter account email (optional, only if you want account-side checks)", False),
    ("smarter_account_password", "Smarter account password (optional)", True),
]

def main():
    os.makedirs(SEC, exist_ok=True)
    os.chmod(SEC, 0o700)
    data = {}
    if os.path.exists(PATH):
        try:
            data = json.loads(open(PATH).read())
        except Exception:
            data = {}
    print("OpenBlinkUp local credential prompt")
    print("Values are stored locally in .secrets/credentials.json (chmod 600). They are NOT printed.")
    print("Press Enter to keep existing value unchanged.\n")
    for key, label, secret in FIELDS:
        existing = bool(data.get(key))
        prompt = f"{label} [{'set' if existing else 'empty'}]: "
        val = getpass.getpass(prompt) if secret else input(prompt)
        if val:
            data[key] = val
        elif key not in data:
            data[key] = ""
    with open(PATH, 'w') as f:
        json.dump(data, f, indent=2)
    os.chmod(PATH, 0o600)
    print(f"\nSaved (values not shown). File: {PATH}")
    print("Permissions:", oct(os.stat(PATH).st_mode & 0o777))

if __name__ == '__main__':
    main()
