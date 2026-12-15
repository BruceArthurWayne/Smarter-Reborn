"""Optional encrypted socket-pair test. No external host or installed certificate."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import socket
import ssl
import tempfile
import unittest
from unittest.mock import patch

from smarter_reborn import mqtt
from smarter_reborn.models import snapshot

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
except ImportError:
    x509 = None


def server_context(folder):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "broker.invalid")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("broker.invalid")]), False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256()))
    pem = serialization.Encoding.PEM
    (folder / "test.pem").write_bytes(cert.public_bytes(pem))
    (folder / "test.key").write_bytes(key.private_bytes(
        pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(folder / "test.pem", folder / "test.key")
    return ctx


def frame(stream):
    header = stream.read(1)
    size = 0
    for shift in range(0, 28, 7):
        b = stream.read(1)[0]
        size += (b & 127) << shift
        if b < 128:
            break
    return header, stream.read(size)


class TestEncrypted(unittest.TestCase):
    def accept(self, ctx, peer, payload):
        with ctx.wrap_socket(peer, server_side=True) as tls, tls.makefile("rb") as stream:
            header, connect = frame(stream)
            self.assertEqual(header, b"\x10")
            self.assertEqual(connect[:10], b"\0\4MQTT\4\2\0\x1e")
            tls.sendall(b"\x20\x02\0\0")
            header, body = frame(stream)
            self.assertEqual(header, b"\x32")
            self.assertEqual(body, mqtt.field(mqtt.TOPIC.encode()) + b"\0\1" + payload.encode())
            tls.sendall(b"\x40\x02\0\1")
            self.assertEqual(frame(stream), (b"\xe0", b""))

    @unittest.skipIf(x509 is None, "Optional cryptography dependency missing")
    def test_tls_pair(self):
        with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(1) as pool:
            ctx = server_context(Path(temp))
            payload = snapshot(0)
            env = {"SR_HOST": "broker.invalid", "SR_CA_FILE": str(Path(temp) / "test.pem")}
            client, peer = socket.socketpair()
            client.settimeout(5)
            peer.settimeout(5)
            with client, peer, patch.dict(os.environ, env, clear=True), \
                    patch("socket.create_connection", return_value=client):
                result = pool.submit(self.accept, ctx, peer, payload)
                mqtt.publish(payload)
                result.result(timeout=6)
