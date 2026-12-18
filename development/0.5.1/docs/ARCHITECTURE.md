> Historical development notes. Local details removed. See the repository README before using any scripts.

# Architecture

## Overview

Smarter Reborn is a small local web app + monitor:

- **Backend**: Python (stdlib only) HTTP server
  - serves static frontend
  - exposes JSON API
  - runs periodic network scan/monitor loop
  - stores state in SQLite
  - optionally publishes MQTT discovery/state (availability only)
- **Frontend**: static HTML/CSS/JS dashboard
- **Storage**: SQLite (`app/data/smarter-reborn.db`)

## Components

### `app/backend/db.py`
- SQLite schema and accessors
- seeds the known iKettle 3.0 device

### `app/backend/discovery.py`
- real network observation:
  - `ping` subprocess (ICMP)
  - `ip neigh` / `arp -a` parsing
  - TCP connect() probe (no payload) for visibility
- contains a known-MAC mapping for the user-provided kettle

### `app/backend/mqtt_client.py`
- tiny stdlib MQTT 3.1.1 publisher (QoS 0)
- used for Home Assistant MQTT discovery and state publishing
- publishes only verified entities (reachability, IP)

### `app/backend/main.py`
- HTTP API + static file server
- background monitor thread
- wires discovery -> DB observations -> MQTT publish

## API endpoints

- `GET /api/health`
- `GET /api/status`
- `GET /api/devices`
- `GET /api/devices/<device_id>`
- `POST /api/devices` (upsert metadata)
- `GET /api/scan` (last scan)
- `POST /api/scan` (run real scan now)
- `GET /api/settings`
- `POST /api/settings` (save MQTT settings)
- `POST /api/mqtt/publish-discovery`

## Data model

### devices
Stores known appliances (seeded + user-added).

### observations
Timestamped real probe results (reachable, latency, source, ARP/TCP details JSON).

### settings
Simple key/value settings (MQTT config).

## Monitor loop

Every `SMARTER_POLL_SECONDS` (default 30):
1. load known device IPs from DB
2. run real probes (ARP read + ping + TCP connect probe)
3. record observation rows
4. publish MQTT discovery/state (if configured)

## Safety boundary

The backend contains no code paths that send appliance control commands, no cloud impersonation, no firmware tooling, and no heating actions.


## BlinkUp Manager module (Phase 4)
- `app/backend/blinkup.py` - safe compatibility/diagnostic metadata and validation (no token generation, no cloud bypass).
- `app/backend/db.py` - `pairing_events` table for redacted local event logging (no Wi-Fi passwords/tokens).
- `app/backend/main.py` - BlinkUp API endpoints (`/api/blinkup/*`) for compatibility checks, guided session logging, and post-pairing discovery checks.
- `app/frontend/*` - "Add Appliance (BlinkUp)" wizard UI with flashing-light warning, explicit confirmation, and diagnostics/discovery workflow.
