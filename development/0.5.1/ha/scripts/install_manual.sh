#!/usr/bin/env bash
set -euo pipefail
# Copies integration into a Home Assistant config directory. Does NOT restart HA.
# Usage: ./scripts/install_manual.sh /path/to/homeassistant/config

HA_CONFIG="${1:-}"
if [ -z "$HA_CONFIG" ]; then
  echo "Usage: $0 /path/to/homeassistant/config" >&2
  exit 2
fi
DEST="$HA_CONFIG/custom_components/smarter_reborn"
mkdir -p "$HA_CONFIG/custom_components"
rm -rf "$DEST"
cp -r "$(dirname "$0")/../custom_components/smarter_reborn" "$DEST"
echo "Installed to $DEST"
echo "Restart Home Assistant manually after approval."
