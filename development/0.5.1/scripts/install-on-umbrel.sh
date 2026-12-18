#!/usr/bin/env bash
# Historical standalone installation reference; never replace a managed installation.
echo "Disabled in the source export. Review the Umbrel templates." >&2
exit 1
set -euo pipefail

# Smarter Reborn - Umbrel host install (standalone container, read-only monitoring)
# SAFE: does not reset appliances, erase firmware, bypass auth, change router settings,
# activate heating elements, or modify unrelated services.
# Requires: Docker on Umbrel host. Run on the Umbrel host ().

APP_NAME="smarter-reborn"
IMAGE="smarter-reborn:local"
DATA_DIR="${SMARTER_DATA_DIR:-$HOME/umbrel/app-data/smarter-reborn/data}"
PORT="${SMARTER_PORT:-8080}"
MQTT_HOST="${SMARTER_MQTT_HOST:-}"
MQTT_PORT="${SMARTER_MQTT_PORT:-1883}"
MQTT_USER="${SMARTER_MQTT_USER:-}"
MQTT_PASS="${SMARTER_MQTT_PASS:-}"
MQTT_TOPIC_PREFIX="${SMARTER_MQTT_TOPIC_PREFIX:-smarter-reborn}"
POLL_SECONDS="${SMARTER_POLL_SECONDS:-30}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

echo "==> Smarter Reborn install (read-only monitoring)"
echo "    Source: $SCRIPT_DIR"
echo "    Data:   $DATA_DIR"
echo "    Port:   $PORT"
echo "    MQTT:   $MQTT_HOST:$MQTT_PORT (user=${MQTT_USER:-<none>})"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker not found. Run this on the Umbrel host." >&2
  exit 1
fi

mkdir -p "$DATA_DIR"
echo "==> Building image..."
docker build -t "$IMAGE" -f umbrel-app/Dockerfile .
echo "==> Stopping existing container (if any)..."
docker rm -f "$APP_NAME" >/dev/null 2>&1 || true
echo "==> Starting container..."
docker run -d \
  --name "$APP_NAME" \
  --network host \
  --restart unless-stopped \
  -e SMARTER_HOST=0.0.0.0 \
  -e SMARTER_PORT="$PORT" \
  -e SMARTER_DB=/data/smarter-reborn.db \
  -e SMARTER_POLL_SECONDS="$POLL_SECONDS" \
  -e SMARTER_MQTT_HOST="$MQTT_HOST" \
  -e SMARTER_MQTT_PORT="$MQTT_PORT" \
  -e SMARTER_MQTT_USER="$MQTT_USER" \
  -e SMARTER_MQTT_PASS="$MQTT_PASS" \
  -e SMARTER_MQTT_TOPIC_PREFIX="$MQTT_TOPIC_PREFIX" \
  -v "$DATA_DIR:/data" \
  "$IMAGE"

echo "==> Started."
echo "Dashboard: :${PORT}/"
echo "Health:    curl http://127.0.0.1:${PORT}/api/health"
