#!/usr/bin/env bash
set -euo pipefail
# Removes integration from a Home Assistant config directory. Does NOT restart HA.
HA_CONFIG="${1:-}"
if [ -z "$HA_CONFIG" ]; then
  echo "Usage: $0 /path/to/homeassistant/config" >&2
  exit 2
fi
DEST="$HA_CONFIG/custom_components/smarter_reborn"
rm -rf "$DEST"
echo "Removed $DEST (if it existed). Restart Home Assistant manually after approval."
