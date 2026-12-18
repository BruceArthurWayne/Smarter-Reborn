> Historical development notes. Local details removed. See the repository README before using any scripts.

# Installation (Manual / HACS) - No live deployment performed

## Manual
1. Backup your Home Assistant config.
2. Copy `custom_components/smarter_reborn` into `<HA config>/custom_components/smarter_reborn`.
3. Restart Home Assistant (requires your approval).
4. Settings -> Devices & Services -> Add Integration -> "Smarter Reborn".
5. Enter optional router/bridge/MQTT credentials (stored by HA). Leave blank if unknown.

## HACS (custom repo)
1. Add this repository as a custom HACS integration repo.
2. Install "Smarter Reborn".
3. Restart Home Assistant.

## No-control guarantee
This version does not expose boil/brew/grind/heater commands. Diagnostics only.
