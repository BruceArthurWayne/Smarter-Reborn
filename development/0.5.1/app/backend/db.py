import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

DEFAULT_DB = os.environ.get("SMARTER_DB", "app/data/smarter-reborn.db")


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect(db_path: str = DEFAULT_DB) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT UNIQUE,
            name TEXT NOT NULL,
            model TEXT,
            manufacturer TEXT,
            ip TEXT,
            mac TEXT,
            protocol TEXT,
            adapter_type TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            source TEXT NOT NULL,
            ip TEXT,
            mac TEXT,
            reachable INTEGER,
            latency_ms REAL,
            details TEXT,
            FOREIGN KEY(device_id) REFERENCES devices(device_id)
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pairing_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            event_type TEXT NOT NULL,
            level TEXT NOT NULL,
            device_id TEXT,
            ip TEXT,
            mac TEXT,
            ssid_redacted TEXT,
            message TEXT NOT NULL,
            details TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_observations_device_time ON observations(device_id, observed_at DESC);
        CREATE INDEX IF NOT EXISTS idx_pairing_events_time ON pairing_events(created_at DESC);
        """
    )
    # lightweight migration for existing DBs
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(devices)").fetchall()]
    if "adapter_type" not in cols:
        conn.execute("ALTER TABLE devices ADD COLUMN adapter_type TEXT")
    conn.commit()
    seed_devices(conn)


def seed_devices(conn: sqlite3.Connection) -> None:
    now = utcnow()
    known = [
        {
            "device_id": "ikettle-3g-unconfirmed",
            "name": "Smarter iKettle 3.0",
            "model": "SMKET01",
            "manufacturer": "Smarter (original vendor) / Electric Imp module",
            "ip": None,
            "mac": None,
            "protocol": "Electric Imp imp005 cloud (stock); no verified safe local control API",
            "adapter_type": "ikettle_v3",
            "notes": "Placeholder; no verified telemetry.",
        },
        {
            "device_id": "smarter-coffee-2g-unconfirmed",
            "name": "Smarter Coffee 2nd Gen (unconfirmed)",
            "model": "SMC01 (expected, 2nd Gen)",
            "manufacturer": "Smarter (Electric Imp / BlinkUp)",
            "ip": None,
            "mac": None,
            "protocol": "Electric Imp cloud (BlinkUp). No verified local LAN control protocol.",
            "adapter_type": "smarter_coffee_v2",
            "notes": "Placeholder; no verified telemetry.",
        },
        {
            "device_id": "smarter-fridgecam-unconfirmed",
            "name": "Smarter FridgeCam (unconfirmed)",
            "model": "SFC01 (expected)",
            "manufacturer": "Smarter (Electric Imp / BlinkUp)",
            "ip": None,
            "mac": None,
            "protocol": "Electric Imp cloud (BlinkUp). No verified local control/telemetry API.",
            "adapter_type": "fridgecam",
            "notes": "Placeholder; no verified telemetry.",
        },
    ]
    for d in known:
        existing = conn.execute("SELECT device_id FROM devices WHERE device_id = ? OR adapter_type = ?", (d["device_id"],d["adapter_type"])).fetchone()
        if not existing:
            conn.execute(
                """
                INSERT INTO devices (device_id, name, model, manufacturer, ip, mac, protocol, adapter_type, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (d["device_id"], d["name"], d["model"], d["manufacturer"], d["ip"], d["mac"], d["protocol"], d["adapter_type"], d["notes"], now, now),
            )
    conn.commit()


def list_devices(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT d.*, o.observed_at AS last_seen, o.reachable AS last_reachable, o.latency_ms AS last_latency_ms, o.source AS last_source
        FROM devices d
        LEFT JOIN observations o ON o.id = (
            SELECT id FROM observations WHERE device_id = d.device_id ORDER BY observed_at DESC LIMIT 1
        )
        ORDER BY CASE WHEN d.ip IS NULL THEN 1 ELSE 0 END, d.name
        """
    ).fetchall()
    return [dict(r) for r in rows]


def get_device(conn: sqlite3.Connection, device_id: str) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        """
        SELECT d.*, o.observed_at AS last_seen, o.reachable AS last_reachable, o.latency_ms AS last_latency_ms, o.source AS last_source, o.details AS last_details
        FROM devices d
        LEFT JOIN observations o ON o.id = (
            SELECT id FROM observations WHERE device_id = d.device_id ORDER BY observed_at DESC LIMIT 1
        )
        WHERE d.device_id = ?
        """,
        (device_id,),
    ).fetchone()
    return dict(row) if row else None


def upsert_device(conn: sqlite3.Connection, data: Dict[str, Any]) -> Dict[str, Any]:
    now = utcnow()
    device_id = data.get("device_id") or (data.get("mac", "").lower().replace(":", "") if data.get("mac") else None)
    if not device_id:
        # allow IP-only registration for unconfirmed devices
        ip = (data.get("ip") or "").strip()
        if ip:
            device_id = "manual-" + ip.replace(".", "-")
        else:
            raise ValueError("device_id or mac or ip is required")
    existing = conn.execute("SELECT device_id FROM devices WHERE device_id=?", (device_id,)).fetchone()
    fields = {
        "name": data.get("name") or "Unknown Smarter device",
        "model": data.get("model"),
        "manufacturer": data.get("manufacturer"),
        "ip": (data.get("ip") or None),
        "mac": (data.get("mac") or "").upper() or None,
        "protocol": data.get("protocol"),
        "adapter_type": data.get("adapter_type"),
        "notes": data.get("notes"),
    }
    if existing:
        conn.execute(
            """
            UPDATE devices SET name=?, model=?, manufacturer=?, ip=COALESCE(?, ip), mac=COALESCE(?, mac), protocol=?, adapter_type=COALESCE(?, adapter_type), notes=?, updated_at=?
            WHERE device_id=?
            """,
            (fields["name"], fields["model"], fields["manufacturer"], fields["ip"], fields["mac"], fields["protocol"], fields["adapter_type"], fields["notes"], now, device_id),
        )
    else:
        conn.execute(
            """
            INSERT INTO devices (device_id, name, model, manufacturer, ip, mac, protocol, adapter_type, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (device_id, fields["name"], fields["model"], fields["manufacturer"], fields["ip"], fields["mac"], fields["protocol"], fields["adapter_type"], fields["notes"], now, now),
        )
    conn.commit()
    return get_device(conn, device_id)  # type: ignore


def record_observation(conn: sqlite3.Connection, device_id: str, *, source: str, ip: Optional[str], mac: Optional[str], reachable: Optional[bool], latency_ms: Optional[float], details: Optional[str] = None) -> None:
    conn.execute(
        """
        INSERT INTO observations (device_id, observed_at, source, ip, mac, reachable, latency_ms, details)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (device_id, utcnow(), source, ip, mac.upper() if mac else None, None if reachable is None else int(bool(reachable)), latency_ms, details),
    )
    conn.execute(
        "UPDATE devices SET ip=COALESCE(?, ip), mac=COALESCE(?, mac), updated_at=? WHERE device_id=?",
        (ip, mac.upper() if mac else None, utcnow(), device_id),
    )
    conn.commit()


def list_observations(conn: sqlite3.Connection, device_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM observations WHERE device_id=? ORDER BY observed_at DESC LIMIT ?",
        (device_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def get_setting(conn: sqlite3.Connection, key: str, default: Optional[str] = None) -> Optional[str]:
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings(key, value, updated_at) VALUES(?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        (key, value, utcnow()),
    )
    conn.commit()


def add_pairing_event(conn: sqlite3.Connection, *, event_type: str, level: str = "info", message: str, device_id: Optional[str] = None, ip: Optional[str] = None, mac: Optional[str] = None, ssid_redacted: Optional[str] = None, details: Optional[str] = None) -> None:
    # SECURITY: never store passwords/tokens. Caller must redact secrets.
    conn.execute(
        """
        INSERT INTO pairing_events (created_at, event_type, level, device_id, ip, mac, ssid_redacted, message, details)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (utcnow(), event_type, level, device_id, ip, mac.upper() if mac else None, ssid_redacted, message, details),
    )
    conn.commit()


def list_pairing_events(conn: sqlite3.Connection, limit: int = 100) -> List[Dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM pairing_events ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]
