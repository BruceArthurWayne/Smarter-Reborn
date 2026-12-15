"""Single-shot MQTT 3.1.1 publisher. One QoS 1 message per TLS connection."""
from pathlib import Path
import os
import socket
import ssl
import uuid

TOPIC = "smarter_reborn/simulation/v1/state"


def field(data):
    if len(data) > 65535:
        raise ValueError("MQTT field too long")
    return len(data).to_bytes(2, "big") + data


def packet(header, body):
    size = len(body)
    if size > 268435455:
        raise ValueError("MQTT packet too large")
    result = bytearray([header])
    while True:
        size, digit = divmod(size, 128)
        result.append(digit | (128 if size else 0))
        if not size:
            return bytes(result) + body


def expect(stream, expected):
    while expected:
        part = stream.recv(len(expected))
        if not part or not expected.startswith(part):
            raise ConnectionError("Invalid MQTT acknowledgement")
        expected = expected[len(part):]


def exchange(stream, payload, credentials=None):
    client_id = ("sr" + uuid.uuid4().hex[:20]).encode()
    flags = 2  # clean session
    data = field(client_id)
    if credentials is not None:
        flags |= 0xC0
        data += field(credentials[0]) + field(credentials[1])
    stream.sendall(packet(0x10, field(b"MQTT") + bytes([4, flags, 0, 30]) + data))
    expect(stream, b"\x20\x02\x00\x00")
    stream.sendall(packet(0x32, field(TOPIC.encode()) + b"\x00\x01" + payload.encode()))
    expect(stream, b"\x40\x02\x00\x01")
    stream.sendall(b"\xe0\x00")


def publish(payload):
    host = os.environ["SR_HOST"]
    port = int(os.getenv("SR_PORT", "8883"))
    paths = [os.getenv("SR_USER_FILE"), os.getenv("SR_PASSWORD_FILE")]
    credentials = None
    if any(paths):
        if not all(paths):
            raise ValueError("Both files required")
        credentials = tuple(Path(p).read_bytes().rstrip(b"\r\n") for p in paths)
        if not all(credentials) or b"\0" in credentials[0]:
            raise ValueError("Invalid credentials")
        credentials[0].decode("utf-8")
    context = ssl.create_default_context(cafile=os.getenv("SR_CA_FILE"))
    with socket.create_connection((host, port), timeout=5) as sock:
        with context.wrap_socket(sock, server_hostname=host) as stream:
            exchange(stream, payload, credentials)
