import io
import json
import os
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

from smarter_reborn import mqtt
from smarter_reborn.models import Appliance, snapshot
from smarter_reborn.__main__ import main
from custom_components.smarter_reborn import protocol


class FakeBroker:
    def __init__(self, replies=b"\x20\x02\0\0\x40\x02\0\x01"):
        self.replies = io.BytesIO(replies)
        self.frames = []

    def sendall(self, frame):
        self.frames.append(frame)

    def recv(self, size):
        return self.replies.read(1)


class TestBridge(unittest.TestCase):
    def test_default_is_offline(self):
        with patch("socket.create_connection") as dial, patch("sys.argv", ["sr"]), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(), 0)
            self.assertTrue(protocol.decode(out.getvalue()))
            dial.assert_not_called()

    def test_cycle(self):
        self.assertEqual(protocol.TOPIC, mqtt.TOPIC)
        rows = [protocol.decode(snapshot(i))["devices"] for i in range(100)]
        self.assertEqual(set(rows[0]), {"kettle", "coffee", "fridgecam"})
        for device, key, _ in protocol.FIELDS:
            self.assertGreater(len({r[device][key] for r in rows}), 1)

    def test_extension(self):
        extra = Appliance("demo", lambda n: {"reading": n})
        self.assertEqual(json.loads(snapshot(3, [extra]))["devices"]["demo"]["reading"], 3)
        with self.assertRaises(ValueError):
            snapshot(1, [extra, extra])
        with self.assertRaises(ValueError):
            snapshot(-1)

    def test_invalid(self):
        for raw in ("", "null", "[]", "{}", "x" * 4100, b"\xff", "[" * 1200):
            self.assertIsNone(protocol.decode(raw))
        for update in (dict(version=True), dict(version=2), dict(simulated=1),
                       dict(sent=0), dict(sent=10**12), dict(devices={})):
            self.assertIsNone(protocol.decode(json.dumps(json.loads(snapshot(0)) | update)))
        for invalid in (True, 101, -1, None, "20"):
            data = json.loads(snapshot(0))
            data["devices"]["kettle"]["water_c"] = invalid
            self.assertIsNone(protocol.decode(json.dumps(data)))

    def test_length(self):
        self.assertEqual(mqtt.packet(16, bytes(127))[:2], b"\x10\x7f")
        self.assertEqual(mqtt.packet(16, bytes(128))[:3], b"\x10\x80\x01")

    def test_publish_only(self):
        broker = FakeBroker()
        payload = snapshot(5)
        mqtt.exchange(broker, payload, (b"dummy", b"fixture"))
        connect, pub, close = broker.frames
        self.assertEqual(connect[2:12], b"\0\4MQTT\4\xc2\0\x1e")
        self.assertEqual(pub[0], 0x32)
        self.assertEqual((pub[1] & 127) + 128 * pub[2], len(pub) - 3)
        self.assertEqual(pub[3:], mqtt.field(protocol.TOPIC.encode()) + b"\0\1" + payload.encode())
        self.assertEqual(close, b"\xe0\0")

    def test_refusal_and_wrong_ack(self):
        for replies in (b"", b"\x20\x02\0\5", b"\x20\x02\0\0\x40\x02\0\2"):
            with self.assertRaises(ConnectionError):
                mqtt.exchange(FakeBroker(replies), snapshot(0))

    @patch.dict(os.environ, {"SR_HOST": "broker.invalid"}, clear=True)
    def test_tls(self):
        with patch("socket.create_connection") as dial, patch("ssl.create_default_context") as ctx, \
                patch.object(mqtt, "exchange") as send:
            mqtt.publish(snapshot(0))
            dial.assert_called_once_with(("broker.invalid", 8883), timeout=5)
            ctx.return_value.wrap_socket.assert_called_once_with(
                dial.return_value.__enter__.return_value, server_hostname="broker.invalid")
            send.assert_called_once()

    @patch.dict(os.environ, {"SR_HOST": "broker.invalid", "SR_USER_FILE": "missing"}, clear=True)
    def test_partial_credentials(self):
        with patch("socket.create_connection") as dial, self.assertRaises(ValueError):
            mqtt.publish(snapshot(0))
        dial.assert_not_called()

    def test_redaction(self):
        with patch("smarter_reborn.__main__.publish", side_effect=OSError("private-marker")), \
                patch("sys.argv", ["sr", "--mqtt"]), redirect_stderr(io.StringIO()) as log:
            self.assertEqual(main(), 1)
            self.assertNotIn("private-marker", log.getvalue())
