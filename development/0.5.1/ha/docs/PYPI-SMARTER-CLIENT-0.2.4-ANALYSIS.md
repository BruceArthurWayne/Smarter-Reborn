> Historical development notes. Local details removed. See the repository README before using any scripts.

# smarter-client==0.2.4 (PyPI) - Source Inspection (read-only)

## Availability (verified)
- PyPI metadata available: `smarter-client 0.2.4` (MIT, author @kbirger).
- Source distribution downloaded locally for inspection (no global install):
  - `https://files.pythonhosted.org/packages/44/14/fecd0644cde2cb23b566ed16efd46cc09cb5161f358b7312b92e69aa5239/smarter_client-0.2.4.tar.gz`
- Extracted to: `<workspace>/smarter-reborn-research/pypi/smarter_client-0.2.4/`

## What it contains (verified from source)
- Firebase/Pyrebase-based client (`smarter_client/domain/smarter_client.py`):
  - `sign_in(email, password)` via Firebase Auth
  - refresh token handling
  - reads/writes Firebase Realtime Database paths: `users`, `networks`, `devices`, `devices/<id>/commands/*`, status/settings
  - `watch_device_attribute()` stream subscription
- Embedded Firebase project config for `smarter-live` (public app config in package) and uses `pyrebase-air`.
- Managed device wrappers:
  - `SmarterKettleV3` only (`SMKET01`)
  - No Coffee V2 (`SMC01`) wrapper
  - No FridgeCam (`SFC01`) wrapper
- Discovery pattern: load user networks -> devices -> wrap by `device.status.device_model`.

## Implications for Smarter Reborn
- **Coffee V2 / FridgeCam support is NOT present** in this package.
- The historical auth/discovery/state model is visible (Firebase + RTDB + command push), but it is **not evidence the backend still works** (upstream HA integration archived due to manufacturer cloud failures).
- Reuse is limited to *patterns* (config flow, coordinator/entity mapping, command/status model) under MIT attribution; live use would require authorized account and a functioning backend.

## Safety decision
- Do not enable any control commands (boil/brew/grind). 
- Treat cloud/Firebase adapter as experimental/unknown until a real, authorized, read-only login + device discovery test is explicitly approved and successful.
