#!/usr/bin/env bash
# Historical standalone installation reference; never replace a managed installation.
echo "Disabled in the source export. Review the Umbrel templates." >&2
exit 1
# Run ON THE UMBREL HOST after copying the smarter-reborn folder there.
# Securely supply MQTT credentials via env vars (do not hardcode secrets).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "$DIR/scripts/install-on-umbrel.sh"
