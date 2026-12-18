> Historical development notes. Local details removed. See the repository README before using any scripts.

# Smarter Reborn - Installation Command (Umbrel host)

**Important:** I cannot execute this from this workspace (no Umbrel SSH/Docker access). Run it on the Umbrel host (`<local-address>`). This is read-only monitoring only.

## 1) Copy the project to Umbrel host
Copy the `smarter-reborn/` folder to the Umbrel host (method of your choice: scp/USB/git). Example destination:
`/home/umbrel/smarter-reborn`

## 2) Single terminal install command (run on Umbrel host)

```bash
# Obsolete command removed. See the Umbrel templates.
```

Replace `YOUR_MQTT_USER` / `YOUR_MQTT_PASS` with your existing broker credentials. If broker allows anonymous read/write (not recommended), omit them.

## 3) What it does (safe)
- Builds local Docker image from `umbrel-app/Dockerfile`
- Runs container `smarter-reborn` with `--network host` (needed for LAN ping/ARP discovery)
- Mounts persistent data to `~/umbrel/app-data/smarter-reborn/data`
- Exposes dashboard on `http://<local-address>:8080`
- Configures MQTT for **read-only availability** publishing to `<local-address>:1883`

## 4) Verify
```bash
docker logs --tail=50 smarter-reborn
curl http://127.0.0.1:8080/api/health
curl http://127.0.0.1:8080/api/status
```

## 5) Add to Home Assistant (MQTT discovery)
In the Smarter Reborn UI: **Home Assistant** -> Save settings -> **Publish discovery/state now**.
This publishes only availability/connectivity + IP sensors (no control).

## 6) Security note
- Do not expose port 8080 to the internet.
- Provide MQTT credentials via env vars (as above), not hardcoded in files.
- The app does not support heater control and does not send appliance commands.
