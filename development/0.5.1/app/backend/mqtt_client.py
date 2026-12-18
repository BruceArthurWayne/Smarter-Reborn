"""
Minimal MQTT 3.1.1 client (stdlib only) for publishing availability/discovery.
Supports QoS 0 publishes only - sufficient for HA discovery/state.

This is intentionally small and dependency-free for the Umbrel/Alpine environment.
"""
import json
import ssl
import hashlib
import ipaddress
import os
import socket
import struct
import threading
import time
from typing import Any, Dict, Optional


def _encode_utf8(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("!H", len(b)) + b


def _encode_remaining_length(n: int) -> bytes:
    out = bytearray()
    while True:
        encoded = n % 128
        n //= 128
        if n > 0:
            encoded |= 128
        out.append(encoded)
        if n <= 0:
            break
    return bytes(out)


def _pack_connect(client_id: str, username: Optional[str] = None, password: Optional[str] = None, keepalive: int = 60) -> bytes:
    vh = _encode_utf8("MQTT") + bytes([4])  # protocol level 4
    flags = 0x02  # clean session
    payload = _encode_utf8(client_id)
    if username:
        flags |= 0x80
    if password:
        flags |= 0x40
    vh += bytes([flags]) + struct.pack("!H", keepalive)
    if username:
        payload += _encode_utf8(username)
    if password:
        payload += _encode_utf8(password)
    pkt = bytes([0x10]) + _encode_remaining_length(len(vh) + len(payload)) + vh + payload
    return pkt


def _pack_publish(topic: str, payload: bytes, retain: bool = False) -> bytes:
    flags = 0x01 if retain else 0x00  # QoS 0
    vh = _encode_utf8(topic)
    body = vh + payload
    return bytes([0x30 | flags]) + _encode_remaining_length(len(body)) + body


def _pack_pingreq() -> bytes:
    return bytes([0xC0, 0x00])


def _pack_disconnect() -> bytes:
    return bytes([0xE0, 0x00])


class MqttPublisher:
    def __init__(self, host: str, port: int = 1883, username: Optional[str] = None, password: Optional[str] = None, client_id: str = "smarter-reborn", keepalive: int = 60):
        self.host = host
        self.port = port
        self.username = username or None
        self.password = password or None
        self.client_id = client_id
        self.keepalive = keepalive
        self._sock: Optional[socket.socket] = None
        self._lock = threading.Lock()
        self._last_ping = 0.0
        self.last_error: Optional[str] = None
        self.connected = False

    def connect(self) -> bool:
        with self._lock:
            return self._connect_locked()

    def _connect_locked(self) -> bool:
        self.close_locked()
        try:
            address = socket.gethostbyname(self.host)
            if not ipaddress.ip_address(address).is_private:
                raise ValueError("Only a local broker is supported")
            s = socket.create_connection((address, self.port), timeout=5)
            if self.username or self.password or self.port == 8883:
                context = ssl.create_default_context()
                s = context.wrap_socket(s, server_hostname=self.host)
            s.settimeout(5)
            s.sendall(_pack_connect(self.client_id, self.username, self.password, self.keepalive))
            # read CONNACK
            hdr = self._recv_exact(s, 2)
            if len(hdr) < 2 or hdr[0] != 0x20:
                raise RuntimeError(f"Unexpected CONNACK header: {hdr!r}")
            rem = hdr[1]
            rest = self._recv_exact(s, rem) if rem else b""
            if len(rest) != 2:
                raise RuntimeError("Incomplete broker acknowledgement")
            if rest[1] != 0:
                raise RuntimeError(f"CONNACK error code {rest[1]}")
            self._sock = s
            self.connected = True
            self.last_error = None
            self._last_ping = time.time()
            return True
        except Exception as e:
            self.last_error = str(e)[:300]
            self.connected = False
            try:
                if 's' in locals():
                    s.close()
            except Exception:
                pass
            self._sock = None
            return False

    def _recv_exact(self, s: socket.socket, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                break
            buf.extend(chunk)
        return bytes(buf)

    def close(self) -> None:
        with self._lock:
            self.close_locked()

    def close_locked(self) -> None:
        if self._sock:
            try:
                self._sock.sendall(_pack_disconnect())
            except Exception:
                pass
            try:
                self._sock.close()
            except Exception:
                pass
        self._sock = None
        self.connected = False

    def publish(self, topic: str, payload: Any, retain: bool = False) -> bool:
        if isinstance(payload, (dict, list)):
            data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        elif isinstance(payload, str):
            data = payload.encode("utf-8")
        elif isinstance(payload, bytes):
            data = payload
        else:
            data = str(payload).encode("utf-8")
        pkt = _pack_publish(topic, data, retain=retain)
        with self._lock:
            if not self._sock:
                if not self._connect_locked():
                    return False
            try:
                # keepalive ping if needed
                if time.time() - self._last_ping > max(15, self.keepalive // 2):
                    self._sock.sendall(_pack_pingreq())
                    self._last_ping = time.time()
                self._sock.sendall(pkt)
                self._last_ping = time.time()
                return True
            except Exception as e:
                self.last_error = str(e)[:300]
                self.connected = False
                try:
                    self._sock.close()
                except Exception:
                    pass
                self._sock = None
                # one retry
                if self._connect_locked():
                    try:
                        self._sock.sendall(pkt)  # type: ignore
                        return True
                    except Exception as e2:
                        self.last_error = str(e2)[:300]
                        self.close_locked()
                return False


def topic_key(device):
    if not device.get("device_id") or not device.get("ip"):
        return None
    return hashlib.sha256(str(device["device_id"]).encode()).hexdigest()[:24]


class MqttManager:
    def __init__(self):
        self._pub: Optional[MqttPublisher] = None
        self._config: Dict[str, Any] = {}

    def configure(self, host: Optional[str], port: int = 1883, username: Optional[str] = None, password: Optional[str] = None, topic_prefix: str = "smarter-reborn"):
        cfg = {"host": host or "", "port": int(port), "username": username or "", "password": password or "", "topic_prefix": topic_prefix or "smarter-reborn"}
        if cfg == self._config and self._pub is not None:
            return
        self._config = cfg
        if self._pub:
            self._pub.close()
            self._pub = None
        if cfg["host"]:
            self._pub = MqttPublisher(cfg["host"], cfg["port"], cfg.get("username") or None, cfg.get("password") or None, client_id="smarter-reborn")

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("host"))

    @property
    def topic_prefix(self) -> str:
        return self._config.get("topic_prefix") or "smarter-reborn"

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "host": self._config.get("host"),
            "port": self._config.get("port"),
            "topic_prefix": self.topic_prefix,
            "connected": bool(self._pub and self._pub.connected),
            "last_error": self._pub.last_error if self._pub else None,
        }

    def publish(self, topic: str, payload: Any, retain: bool = False) -> bool:
        if not self._pub:
            return False
        return self._pub.publish(topic, payload, retain=retain)

    def publish_ha_discovery(self, device: Dict[str, Any]) -> bool:
        """Publish Home Assistant MQTT discovery for VERIFIED entities only (availability)."""
        if not self._pub:
            return False
        device_id = topic_key(device)
        if not device_id:
            return False
        prefix = self.topic_prefix
        state_topic = f"{prefix}/{device_id}/state"
        device_info = {
            "identifiers": [f"smarter_reborn_{device_id}"],
            "name": "Smarter appliance",
            "manufacturer": "Smarter",
        }
        # Availability binary sensor (verified)
        config_topic = f"homeassistant/binary_sensor/smarter_reborn_{device_id}/availability/config"
        config = {
            "name": "Reachable",
            "unique_id": f"smarter_reborn_{device_id}_reachable",
            "state_topic": state_topic,
            "value_template": "{{ value_json.reachable }}",
            "payload_on": "online",
            "payload_off": "offline",
            "availability_topic": f"{prefix}/{device_id}/availability",
            "device": device_info,
            "device_class": "connectivity",
            "expire_after": max(90, int(os.getenv("SMARTER_POLL_SECONDS", "30")) * 3),
        }
        ok1 = self.publish(config_topic, config, retain=True)
        return ok1

    def publish_device_state(self, device: Dict[str, Any]) -> bool:
        if not self._pub:
            return False
        device_id = topic_key(device)
        if not device_id:
            return False
        prefix = self.topic_prefix
        state_topic = f"{prefix}/{device_id}/state"
        reachable = device.get("last_reachable")
        payload = {
            "reachable": "online" if reachable == 1 else "offline" if reachable == 0 else "None",
            "last_seen": device.get("last_seen"),
            "latency_ms": device.get("last_latency_ms"),
            "verified_controls": [],
            "note": "Address reachability only. No live telemetry or appliance control.",
        }
        if not self.publish(f"{prefix}/{device_id}/availability",
                            "online" if reachable in (0,1) else "offline",retain=True):
            return False
        return self.publish(state_topic, payload, retain=False)
