> Historical development notes. Local details removed. See the repository README before using any scripts.

# Cloud Dependency Report

## Findings
- Smarter V3 appliances (Coffee V2/iKettle V3/FridgeCam) are Electric Imp-based and historically cloud-dependent.
- `kbirger/ha-smarter-integration` (archived) states: "Smarter have broken their devices and first party as well as third party control..." and no path forward via original cloud.
- Public endpoint reachability (DNS/TLS) from this network was verified for `smarter.am` / `smarter-live.appspot.com` / `api.electricimp.com` etc., but this does **not** prove appliance-specific API/auth functionality.
- GitHub issue #91 (referenced by user) was not fetchable in this environment (no direct GitHub API/content fetch beyond codeload clones); treat as corroborating context consistent with archived README.

## Implication
- A genuine cloud adapter cannot be marked working without authorized live account + verified working endpoints + observed device state changes.
- This integration defaults to read-only local diagnostics and marks cloud adapters unknown/unavailable.
