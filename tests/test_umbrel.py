import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "smarter-reborn" / "data" / "v1"


class UmbrelTests(unittest.TestCase):
    def test_port_outside_umbrel_machines_range(self):
        manifest = (ROOT / "smarter-reborn/umbrel-app.yml").read_text(encoding="utf8")
        port = int(next(line.split(":")[1] for line in manifest.splitlines()
                        if line.startswith("port:")))
        self.assertNotIn(port, range(40000, 50000))

    def test_models_match(self):
        self.assertEqual((APP / "models.py").read_text(encoding="utf8").strip(),
                         (ROOT / "smarter_reborn/models.py").read_text(encoding="utf8").strip())

    def test_dashboard(self):
        script = """
import server, threading, urllib.request, urllib.error
http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
threading.Thread(target=http.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:' + str(http.server_port)
get = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
assert b'Simulation only' in get(base + '/').read()
assert b'true' in get(base + '/health').read()
for path, data, expected in [('/server.py',None,404),('/api/state',b'x',501)]:
    try:
        get(base + path, data)
    except urllib.error.HTTPError as e:
        assert e.code == expected
    else:
        raise AssertionError()
print(get(base + '/api/state').read().decode())
http.shutdown()
http.server_close()
"""
        raw = subprocess.check_output([sys.executable, "-B", "-c", script], cwd=APP, timeout=12)
        data = json.loads(raw)
        self.assertIs(data["simulated"], True)
        self.assertEqual(set(data["devices"]), {"kettle", "coffee", "fridgecam"})
