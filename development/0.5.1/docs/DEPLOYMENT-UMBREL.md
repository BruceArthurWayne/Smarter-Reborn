> Historical development notes. Local details removed. See the repository README before using any scripts.

# Umbrel Deployment (manual, requires operator action on Umbrel host)

## Why manual
This workspace container cannot deploy to Umbrel directly (no Docker socket, no SSH client/credentials).  
Deployment also modifies Umbrel services, so **operator approval/action is required**.

## Target
- Umbrel host: `<local-address>` (reachable from LAN; SSH/HTTP open)
- App: Smarter Reborn (this folder)
- HA/MQTT target (separate server): `<local-address>` (HA 8123, MQTT 1883)

## Option A — Run as a local Docker container on Umbrel host (simplest)

This is a separate standalone layout, not the existing authenticated Umbrel
gateway deployment. It uses host port 8080 and must not be used to replace the
existing `smarter-reborn` app without a backup and explicit approval.

Copy project to Umbrel host (operator chooses method), then:

```bash
cd /path/to/smarter-reborn
mkdir -p /home/umbrel/umbrel/app-data/smarter-reborn/data  # adjust to your Umbrel layout
docker build -t smarter-reborn:local -f umbrel-app/Dockerfile .
docker run -d --name smarter-reborn \
  --network host \
  --restart unless-stopped \
  -e SMARTER_HOST=0.0.0.0 \
  -e SMARTER_PORT=8080 \
  -e SMARTER_DB=/data/smarter-reborn.db \
  -e SMARTER_POLL_SECONDS=30 \
  -e SMARTER_MQTT_HOST=<local-address> \
  -e SMARTER_MQTT_PORT=1883 \
  -e SMARTER_MQTT_TOPIC_PREFIX=smarter-reborn \
  -v /home/umbrel/umbrel/app-data/smarter-reborn/data:/data \
  smarter-reborn:local
```

Then open `http://<local-address>:8080` (or add a reverse proxy/dashboard entry per your Umbrel setup).

## Option B — Install as Umbrel app (app store / local app)

Use the files in `umbrel-app/`:
- `umbrel-app.yml`
- `docker-compose.yml`
- `Dockerfile`

Note: Umbrel app packaging conventions vary by Umbrel version. The checked-in
Compose uses the private server port `18080` behind the authenticated gateway
on `8371`; it is distinct from Option A's standalone port `8080`.

## MQTT / Home Assistant
- MQTT broker detected at `<local-address>:1883` (port open). Credentials unknown.
- Before publishing discovery/state, confirm broker auth settings.
- Smarter Reborn publishes **availability only** (no control entities).

## Safety
- Do not expose port 8080 publicly without auth.
- No heating control commands are supported/sent.
