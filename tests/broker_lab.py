"""Run inside the disposable, network-disabled lab container only."""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

from custom_components.smarter_reborn.protocol import decode
from smarter_reborn.models import snapshot
from smarter_reborn.mqtt import publish, TOPIC


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cert = str(root / "cert.pem")
        key = str(root / "key.pem")
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
            "-days", "1", "-keyout", key, "-out", cert,
        ], check=True, stderr=subprocess.DEVNULL)
        config = root / "mosquitto.conf"
        config.write_text(f"listener 18883 127.0.0.1\nallow_anonymous true\n"
                          f"certfile {cert}\nkeyfile {key}\npersistence false\n")
        os.environ.clear()
        os.environ.update(SR_HOST="127.0.0.1", SR_PORT="18883", SR_CA_FILE=cert,
                          PATH="/usr/local/bin:/usr/sbin:/usr/bin:/bin", HOME=tmp)
        with subprocess.Popen(["mosquitto", "-c", str(config)]) as broker:
            try:
                for _ in range(50):
                    try:
                        with socket.create_connection(("127.0.0.1", 18883), timeout=1):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("Broker did not start")
                args = ["mosquitto_sub", "-h", "127.0.0.1", "-p", "18883",
                        "--cafile", cert, "-q", "1", "-C", "1", "-t", TOPIC, "-W", "10"]
                with subprocess.Popen(args, stdout=subprocess.PIPE) as sub:
                    try:
                        sample = snapshot(3)
                        for _ in range(25):
                            publish(sample)
                            try:
                                received, _ = sub.communicate(timeout=0.3)
                                break
                            except subprocess.TimeoutExpired:
                                continue
                        else:
                            raise RuntimeError("Subscriber timed out")
                        if sub.returncode or received.strip() != sample.encode() or not decode(received):
                            raise RuntimeError("Unexpected MQTT reading")
                        print("Mosquitto TLS round trip passed for all three simulated appliances")
                    finally:
                        if sub.poll() is None:
                            sub.terminate()
            finally:
                broker.terminate()


if __name__ == "__main__":
    check()
