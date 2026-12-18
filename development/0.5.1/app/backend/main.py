import json
import os
import signal
import sys
import threading
import time
import socket
import ssl
import re
import sqlite3
from services import cloud_checks
from evidence import confidence, correlate, listen, mac_key
import hashlib
import secrets
from kitchen import MODELS, inventory, simulate
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote
from discovery import SERVICES, local_address, LAN, KNOWN_MACS, normalize_mac

from db import (
    DEFAULT_DB,
    connect,
    get_device,
    get_setting,
    init_db,
    list_devices,
    list_observations,
    record_observation,
    set_setting,
    upsert_device,
)
from discovery import identify_device, scan_known_devices, scan_subnet, ping, read_arp_table, tcp_probe
from mqtt_client import MqttManager
from adapters.registry import get_adapters, adapter_by_type
from blinkup import blinkup_info, compatibility_check, redact_ssid
from db import add_pairing_event, list_pairing_events


VERSION = "0.5.1"
BUILD_ID = os.environ.get("SMARTER_BUILD_ID", "development")


def pending_review():
    return bool(os.getenv("SMARTER_REVIEW_MARKER")) and not os.path.isfile(os.environ["SMARTER_REVIEW_MARKER"])
HOST = os.environ.get("SMARTER_HOST", "127.0.0.1")
PORT = int(os.environ.get("SMARTER_PORT", "18080"))
DB_PATH = os.environ.get("SMARTER_DB", DEFAULT_DB)
POLL_SECONDS = max(10, int(os.environ.get("SMARTER_POLL_SECONDS", "30")))
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


def json_bytes(obj) -> bytes:
    return json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8")


class AppState:
    def __init__(self):
        self.conn = connect(DB_PATH)
        if not pending_review():
            init_db(self.conn)
        self.lock = threading.Lock()
        self.publish_pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.scan_lock = threading.Lock()
        self.listen_lock = threading.Lock()
        self.subnet_lock = threading.Lock()
        self.mqtt = MqttManager()
        self._load_mqtt_from_settings()
        for device in list_devices(self.conn):
            if mac_key(device.get('mac')):
                KNOWN_MACS[normalize_mac(device['mac'])] = {k:device[k] for k in ('device_id','adapter_type','model')}
        self.last_scan: dict = {}
        self.last_subnet_scan: dict = {}
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.stop_event = threading.Event()

    def _load_mqtt_from_settings(self):
        host = os.environ.get("SMARTER_MQTT_HOST") or get_setting(self.conn, "mqtt_host", "")
        port = int(os.environ.get("SMARTER_MQTT_PORT") or get_setting(self.conn, "mqtt_port", "1883") or "1883")
        user = os.environ.get("SMARTER_MQTT_USER") or get_setting(self.conn, "mqtt_user", "")
        password = os.environ.get("SMARTER_MQTT_PASS") or get_setting(self.conn, "mqtt_pass", "")
        prefix = os.environ.get("SMARTER_MQTT_TOPIC_PREFIX") or get_setting(self.conn, "mqtt_topic_prefix", "smarter-reborn")
        self.mqtt.configure(host, port, user, password, prefix)

    def start(self):
        self.monitor_thread.start()

    def stop(self):
        self.stop_event.set()
        self.publish_pool.shutdown(wait=False, cancel_futures=True)

    def queue_publish(self, devices):
        if not self.mqtt.enabled or (self.pending and not self.pending.done()):
            return

        def publish():
            for device in devices:
                if self.stop_event.is_set():
                    break
                self.mqtt.publish_ha_discovery(device)
                self.mqtt.publish_device_state(device)
        self.pending = self.publish_pool.submit(publish)

    def _monitor_loop(self):
        time.sleep(2)
        while not self.stop_event.is_set():
            try:
                if not pending_review():
                    self.run_scan(source="monitor")
            except Exception as e:
                print("[monitor] scan error:", type(e).__name__, file=sys.stderr)
            self.stop_event.wait(POLL_SECONDS)

    def run_scan(self, source: str = "manual") -> dict:
        with self.scan_lock:
            return self._scan(source)

    def _scan(self, source):
        with self.lock:
            devices = list_devices(self.conn)
            known_ips = [d["ip"] for d in devices if d.get("ip")]
        scan = scan_known_devices(known_ips + (list(SERVICES) if source == "manual" else []))
        changed = []
        with self.lock:
            devices = list_devices(self.conn)
            by_ip = {d["ip"]: d for d in devices if d.get("ip")
                     and sum(x.get("ip")==d["ip"] for x in devices)==1}
            for r in scan.get("known_ip_results", []):
                ip = r.get("ip")
                dev = by_ip.get(ip)
                if not dev:
                    mac = r.get("mac")
                    ident = identify_device(ip, mac)
                    if ident:
                        dev = get_device(self.conn, ident["device_id"])
                if not dev:
                    continue
                pr = r.get("ping", {})
                reachable = pr.get("reachable")
                latency = pr.get("latency_ms")
                mac = r.get("mac") or (r.get("arp") or {}).get("mac")
                if mac and dev.get("mac") and mac_key(mac) != mac_key(dev["mac"]):
                    r["label"] = "MAC mismatch — identity unknown"
                    r["confidence"] = "UNIDENTIFIED"
                    r["classification_reason"] = "Saved identity conflicts with observed hardware"
                    r["ping"] = {"reachable":None,"latency_ms":None}
                    mac = reachable = latency = None
                else:
                    previous = list_observations(self.conn,dev["device_id"],limit=2)
                    missed = len(previous)==2 and all(x.get("reachable")==0 and
                        x.get("ip")==ip and mac_key(x.get("mac"))==mac_key(dev.get("mac"))
                        for x in previous)
                    r["confidence"],r["classification_reason"] = confidence(
                        reply=reachable,observed=mac,expected=dev.get("mac"),offline=missed)
                details = json.dumps({
                    "arp_state": (r.get("arp") or {}).get("state"),
                    "port_probes": r.get("port_probes"),
                    "known_match": r.get("known_match"),
                }, ensure_ascii=False)
                # An address reply cannot establish a hardware identity.
                record_observation(self.conn, dev["device_id"], source=source, ip=ip, mac=mac if dev.get("mac") else None, reachable=reachable, latency_ms=latency, details=details)
                updated = get_device(self.conn, dev["device_id"])
                if updated:
                    changed.append(updated)
        if source == "manual":
            scan["services"] = [dict(r, checked_at=scan["scanned_at"])
                                for r in scan["known_ip_results"] if r["ip"] in SERVICES]
        else:
            scan["services"] = self.last_scan.get("services", [])
        self.last_scan = scan
        self.queue_publish(changed)
        return scan

    def run_subnet_scan(self, subnet: str, ports=None) -> dict:
        if not self.subnet_lock.acquire(blocking=False):
            raise ValueError("Subnet scan in progress")
        try:
            result = scan_subnet(subnet, ports=ports or [2081])
        finally:
            self.subnet_lock.release()
        for finding in result.get("open_port_findings", []):
            hints = []
            for adapter in get_adapters():
                ident = adapter.identify(ip=finding.get("ip"), mac=finding.get("mac"), ports=[finding.get("port")])
                if ident:
                    hints.append({"adapter_type": adapter.adapter_type, "confidence": ident.get("confidence"), "name": ident.get("name")})
            finding["adapter_hints"] = hints
        self.last_subnet_scan = result
        return result

    def get_settings_payload(self) -> dict:
        with self.lock:
            return {
                "mqtt_host": os.environ.get("SMARTER_MQTT_HOST") or get_setting(self.conn, "mqtt_host", ""),
                "mqtt_port": int(os.environ.get("SMARTER_MQTT_PORT") or get_setting(self.conn, "mqtt_port", "1883") or "1883"),
                "broker_locked": bool(os.environ.get("SMARTER_MQTT_USER") or os.environ.get("SMARTER_MQTT_PASS")
                                      or get_setting(self.conn, "mqtt_user", "") or get_setting(self.conn, "mqtt_pass", "")),
                "mqtt_has_password": bool(os.environ.get("SMARTER_MQTT_PASS") or get_setting(self.conn, "mqtt_pass", "")),
                "mqtt_topic_prefix": os.environ.get("SMARTER_MQTT_TOPIC_PREFIX") or get_setting(self.conn, "mqtt_topic_prefix", "smarter-reborn"),
                "poll_seconds": POLL_SECONDS,
                "db_path": DB_PATH,
                "env_overrides": {
                    "mqtt_host": bool(os.environ.get("SMARTER_MQTT_HOST")),
                    "mqtt_port": bool(os.environ.get("SMARTER_MQTT_PORT")),
                    "mqtt_user": bool(os.environ.get("SMARTER_MQTT_USER")),
                    "mqtt_pass": bool(os.environ.get("SMARTER_MQTT_PASS")),
                    "mqtt_topic_prefix": bool(os.environ.get("SMARTER_MQTT_TOPIC_PREFIX")),
                }
            }

    def save_settings(self, payload: dict) -> dict:
        current = self.get_settings_payload()
        host = str(payload.get("mqtt_host", current["mqtt_host"])).strip()
        port = int(payload.get("mqtt_port", current["mqtt_port"]))
        if current["broker_locked"] and (host != current["mqtt_host"] or port != current["mqtt_port"]):
            raise ValueError("Change authenticated broker addresses locally.")
        if not 1 <= port <= 65535 or not re.fullmatch(r"[a-zA-Z0-9_.:-]{0,253}", host):
            raise ValueError("Invalid broker address or port")
        if not re.fullmatch(r"[^+#\x00]{1,128}", str(payload.get("mqtt_topic_prefix","default"))):
            raise ValueError("Invalid topic prefix")
        with self.lock:
            if "mqtt_host" in payload and not os.environ.get("SMARTER_MQTT_HOST"):
                set_setting(self.conn, "mqtt_host", str(payload.get("mqtt_host", "")).strip())
            if "mqtt_port" in payload and not os.environ.get("SMARTER_MQTT_PORT"):
                set_setting(self.conn, "mqtt_port", str(int(payload.get("mqtt_port", 1883))))
            if "mqtt_user" in payload and not os.environ.get("SMARTER_MQTT_USER"):
                set_setting(self.conn, "mqtt_user", str(payload.get("mqtt_user", "")).strip())
            if not os.environ.get("SMARTER_MQTT_PASS"):
                if "mqtt_pass" in payload and str(payload.get("mqtt_pass", "")) != "":
                    set_setting(self.conn, "mqtt_pass", str(payload.get("mqtt_pass", "")))
                elif payload.get("clear_mqtt_pass"):
                    set_setting(self.conn, "mqtt_pass", "")
            if "mqtt_topic_prefix" in payload and not os.environ.get("SMARTER_MQTT_TOPIC_PREFIX"):
                set_setting(self.conn, "mqtt_topic_prefix", str(payload.get("mqtt_topic_prefix", "smarter-reborn")).strip() or "smarter-reborn")
            self._load_mqtt_from_settings()
        return self.get_settings_payload()

    def diagnostics(self, target_ip: str = "") -> dict:
        # Safe diagnostics only: ping/arp/tcp connect probes, no payloads, no control.
        ip = (target_ip or "").strip() or ""
        if not local_address(ip):
            raise ValueError("Local address required")
        arp = read_arp_table()
        arp_match = next((e for e in arp if e.get("ip") == ip), None)
        ping_res = ping(ip, timeout_s=1.0)
        ports = [tcp_probe(ip, p, timeout=0.6) for p in (80, 443, 2081, 53)]
        return {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "target_ip": ip,
            "ping": ping_res,
            "arp_match": arp_match,
            "tcp_connect_probes": ports,
            "mqtt": self.mqtt.status(),
            "notes": [
                "Diagnostics are read-only (ICMP ping, ARP lookup, TCP connect probes with no payload).",
                "No control commands, no authentication bypass, no firmware operations.",
            ],
        }


APP = AppState()
_session_key = secrets.token_bytes(32)


def alias(value):
    return hashlib.blake2s(str(value).encode(), key=_session_key, digest_size=12).hexdigest()


def public_result(value):
    """Keep transport identifiers and probe output inside the server."""
    if isinstance(value, list):
        return [public_result(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        if key in {"raw", "details", "last_details", "notes", "db_path", "host", "last_error",
                   "arp_entries", "target_ip", "subnet", "mqtt_user", "mqtt_pass", "mac_address"}:
            continue
        if key in {"device_id", "ip"} and item:
            result[key] = alias(item)
        elif key == "mac":
            result[key] = bool(item)
        elif key == "mqtt_host" and not isinstance(item, bool):
            result[key] = ""
            result["host_configured"] = bool(item)
        elif key == "name" and "device_id" in value:
            result[key] = "Saved appliance"
        elif key == "error" and "port" in value:
            result[key] = "Unavailable" if item else None
        else:
            result[key] = public_result(item)
    return result


class Handler(BaseHTTPRequestHandler):
    server_version = "SmarterReborn/" + VERSION
    timeout = 10

    def log_message(self, fmt, *args):
        if fmt.startswith('"%s"'):
            print("[http]", self.command, args[1])

    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, obj):
        self._send(status, json_bytes(public_result(obj)), "application/json; charset=utf-8")

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if not 0 <= length <= 1048576:
            raise ValueError("Invalid body size")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        return data

    def _serve_static(self, path: str):
        if path == "/":
            path = "/index.html"
        rel = path.lstrip("/")
        fs_path = os.path.abspath(os.path.join(FRONTEND_DIR, rel))
        if os.path.commonpath([FRONTEND_DIR, os.path.realpath(fs_path)]) != FRONTEND_DIR:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden"})
            return
        if os.path.isdir(fs_path):
            fs_path = os.path.join(fs_path, "index.html")
        if not os.path.exists(fs_path) or not os.path.isfile(fs_path):
            index_path = os.path.join(FRONTEND_DIR, "index.html")
            if not os.path.splitext(rel)[1] and os.path.exists(index_path):
                with open(index_path, "rb") as f:
                    self._send(HTTPStatus.OK, f.read(), "text/html; charset=utf-8")
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        ext = os.path.splitext(fs_path)[1].lower()
        ctype = STATIC_TYPES.get(ext, "application/octet-stream")
        with open(fs_path, "rb") as f:
            self._send(HTTPStatus.OK, f.read(), ctype)

    def _dispatch(self, handler):
        try:
            handler()
        except (ValueError, TypeError, AttributeError):
            self._send_json(400, {"error":"Invalid input or unavailable scan. Check the LAN and settings."})
        except sqlite3.Error:
            self._send_json(503, {"error":"Local database unavailable."})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except Exception as exc:
            print("Request failed:", type(exc).__name__, file=sys.stderr)
            self._send_json(500, {"error":"Local request failed."})

    def do_GET(self):
        self._dispatch(self._get)

    def _get(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if pending_review() and path == "/api/diagnostics":
            self._send_json(409, {"error":"Monitoring starts after deployment approval."})
            return

        if path == "/api/kitchen":
            with APP.lock:
                rows = list_devices(APP.conn)
            self._send_json(200, {"devices": inventory(rows, APP.last_scan, max_age=POLL_SECONDS*3),
                                  "build_id":BUILD_ID,
                                  "mqtt": APP.mqtt.enabled, "version": VERSION,
                                  "last_scan": APP.last_scan.get("scanned_at")})
            return
        if path == "/api/health":
            with APP.lock:
                APP.conn.execute("SELECT 1 FROM devices LIMIT 1").fetchone()
            self._send_json(HTTPStatus.OK, {"ok": True, "service": "smarter-reborn", "version":VERSION, "build_id": BUILD_ID, "listener":self.server.server_port, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            return
        if path == "/api/devices":
            with APP.lock:
                devices = list_devices(APP.conn)
            self._send_json(HTTPStatus.OK, {"devices": devices})
            return
        if path.startswith("/api/devices/"):
            reference = unquote(path.split("/", 3)[3])
            with APP.lock:
                device_id = next((d["device_id"] for d in list_devices(APP.conn)
                                  if alias(d["device_id"]) == reference), None)
                dev = get_device(APP.conn, device_id)
                if not dev:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "device not found"})
                    return
                obs = list_observations(APP.conn, device_id, limit=50)
            dev["observations"] = obs
            adapter = adapter_by_type(dev.get("adapter_type") or "")
            dev["adapter"] = {"type": adapter.adapter_type, "display_name": adapter.display_name, "capabilities": adapter.capabilities} if adapter else None
            self._send_json(HTTPStatus.OK, dev)
            return
        if path == "/api/scan":
            self._send_json(HTTPStatus.OK, {"last_scan": APP.last_scan, "note": "Use POST /api/scan to run a new real network scan."})
            return
        if path == "/api/scan/subnet":
            self._send_json(HTTPStatus.OK, {"last_subnet_scan": APP.last_subnet_scan, "note": "Use POST /api/scan/subnet with {subnet:'configured LAN'} to run a real subnet scan."})
            return
        if path == "/api/adapters":
            adapters = [{"type": a.adapter_type, "display_name": a.display_name, "supported_models": a.supported_models, "capabilities": a.capabilities, "safe_actions": a.safe_actions()} for a in get_adapters()]
            self._send_json(HTTPStatus.OK, {"adapters": adapters})
            return
        if path == "/api/settings":
            self._send_json(HTTPStatus.OK, {"settings": APP.get_settings_payload(), "mqtt": APP.mqtt.status()})
            return
        if path == "/api/status":
            with APP.lock:
                devices = list_devices(APP.conn)
                self._send_json(HTTPStatus.OK, {"service": "smarter-reborn", "version": VERSION, "build_id": BUILD_ID, "poll_seconds": POLL_SECONDS, "device_count": len(devices), "mqtt": APP.mqtt.status(), "last_scan_at": APP.last_scan.get("scanned_at"), "last_subnet_scan_at": APP.last_subnet_scan.get("scanned_at")})
            return
        if path == "/api/diagnostics":
            qs = {}
            if "?" in self.path:
                from urllib.parse import parse_qs
                qs = parse_qs(parsed.query)
            target = (qs.get("ip") or [""])[0]
            self._send_json(HTTPStatus.OK, APP.diagnostics(target))
            return
        if path == "/api/blinkup/info":
            self._send_json(HTTPStatus.OK, blinkup_info())
            return
        if path == "/api/blinkup/events":
            with APP.lock:
                events = list_pairing_events(APP.conn, limit=100)
            self._send_json(HTTPStatus.OK, {"event_count": len(events)})
            return
        if path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        self._serve_static(path)

    def do_POST(self):  # noqa: N802
        if self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site") or self.headers.get_content_type() != "application/json":
            self._send_json(403, {"error":"Use the local dashboard."})
            return
        self._dispatch(self._post)

    def _post(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if pending_review() and path != "/api/simulate":
            self._send_json(409, {"error":"Only simulations are available during deployment verification."})
            return
        payload = self._read_json()

        if path == "/api/simulate":
            try:
                result = simulate(payload)
            except ValueError:
                self._send_json(400, {"error": "Check the simulation settings and try again."})
                return
            self._send_json(200, result)
            return
        if path == "/api/monitor":
            model = payload.get("model")
            address = payload.get("address")
            if not isinstance(model, str) or model not in MODELS or not isinstance(address, str) or not local_address(address):
                self._send_json(400, {"error": "Use a reserved local IPv4 address."})
                return
            with APP.lock:
                devices = list_devices(APP.conn)
                matches = [d for d in devices if d.get("adapter_type") == MODELS[model]]
                if len(matches) != 1 or matches[0].get("ip") or any(d.get("ip") == address for d in devices):
                    self._send_json(409, {"error": "A saved address or duplicate record needs private review."})
                    return
                with APP.conn:
                    APP.conn.execute("UPDATE devices SET ip=? WHERE device_id=? AND ip IS NULL",
                                     (address, matches[0]["device_id"]))
            self._send_json(200, {"saved": True, "registered": False})
            return
        if path == "/api/evidence":
            if not APP.listen_lock.acquire(blocking=False):
                self._send_json(409, {"error":"A listening window is already open."})
                return
            try:
                announcements, listeners = listen()
                with APP.lock:
                    saved = {model:d.get("mac") for d in list_devices(APP.conn)
                             for model,adapter in MODELS.items() if d.get("adapter_type")==adapter}
                records = [{"source":"arp","mac":row["mac"]} for row in read_arp_table()
                           if row.get("mac") and row.get("state") not in ("FAILED","INCOMPLETE")]
                result = correlate(records+announcements,saved)
                self._send_json(200,{**result,"listeners":listeners,"neighbours":len(records)})
            finally:
                APP.listen_lock.release()
            return
        if path == "/api/cloud":
            self._send_json(200, {"checks": cloud_checks()})
            return
        if path == "/api/scan":
            scan = APP.run_scan(source="manual")
            self._send_json(HTTPStatus.OK, {"ok": True, "scan": scan})
            return
        if path == "/api/scan/subnet":
            subnet = (payload.get("subnet") or "").strip() or (str(LAN) if LAN else "")
            ports = payload.get("ports") or [2081]
            try:
                import ipaddress
                net = ipaddress.ip_network(subnet, strict=False)
                if net.num_addresses > 256:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Subnet too large; max /24."})
                    return
            except Exception as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Configure SMARTER_LAN with a private /24 or smaller network first."})
                return
            result = APP.run_subnet_scan(str(net), ports=ports)
            self._send_json(HTTPStatus.OK, {"ok": True, "scan": result})
            return
        if path == "/api/devices":
            try:
                if payload.get("ip") and not local_address(payload["ip"]):
                    raise ValueError
                with APP.lock:
                    dev = upsert_device(APP.conn, payload)
                self._send_json(HTTPStatus.OK, {"ok": True, "device": dev})
            except Exception as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Check the local device details."})
            return
        if path == "/api/settings":
            try:
                settings = APP.save_settings(payload or {})
                with APP.lock:
                    devices = list_devices(APP.conn)
                APP.queue_publish(devices)
                self._send_json(HTTPStatus.OK, {"ok": True, "settings": settings, "mqtt": APP.mqtt.status()})
            except Exception as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Check MQTT settings and locked fields."})
            return
        if path == "/api/mqtt/publish-discovery":
            with APP.lock:
                devices = list_devices(APP.conn)
            results = []
            for d in devices:
                results.append({"device_id": d.get("device_id"), "discovery": APP.mqtt.publish_ha_discovery(d), "state": APP.mqtt.publish_device_state(d)})
            self._send_json(HTTPStatus.OK, {"ok": True, "mqtt": APP.mqtt.status(), "results": results})
            return
        if path == "/api/blinkup/compatibility":
            self._send_json(200, {"ok": False, "registered": False, "mode": "guidance",
                                  "blockers": ["Official SDK and manufacturer authorisation required."]})
            return
        if path in ("/api/blinkup/event", "/api/blinkup/pairing/start"):
            self._send_json(403, {"error": "Registration and free-text pairing logs are disabled."})
            return
        if path == "/api/blinkup/pairing/check":
            # Safe post-pairing check: compare before/after subnet snapshot for new hosts.
            before = (payload or {}).get("before_scan") or {}
            subnet = str((payload or {}).get("subnet") or (str(LAN) if LAN else ""))
            after = APP.run_subnet_scan(subnet, ports=[2081])
            before_ips = {h.get("ip") for h in (before.get("alive_hosts") or []) if h.get("ip")}
            after_ips = {h.get("ip") for h in (after.get("alive_hosts") or []) if h.get("ip")}
            new_ips = sorted(list(after_ips - before_ips))
            # only return MACs for new IPs if visible in ARP (real)
            arp = {e.get("ip"): e for e in (read_arp_table() or []) if e.get("ip")}
            candidates = []
            for ip in new_ips:
                e = arp.get(ip) or {}
                candidates.append({"ip": ip, "mac": e.get("mac"), "arp_state": e.get("state")})
            with APP.lock:
                add_pairing_event(APP.conn, event_type="pairing_check", level="info", message=f"Post-pairing discovery check completed ({len(candidates)} new IP candidate(s))", details=json.dumps({"subnet": subnet, "new_candidates": candidates}, ensure_ascii=False))
            self._send_json(HTTPStatus.OK, {"ok": True, "before_count": len(before_ips), "after_count": len(after_ips), "new_candidates": candidates, "after_scan": after})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_PUT(self):  # noqa: N802
        self.do_POST()


def main():
    APP.start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Smarter Reborn listening on http://{HOST}:{PORT} (db={DB_PATH})")

    def _shutdown(signum, frame):
        print(f"Shutting down ({signum})...")
        APP.stop()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
