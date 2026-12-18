> Historical development notes. Local details removed. See the repository README before using any scripts.

# Attribution / Source Review

This project was built as an independent, diagnostics-first integration. It does **not** copy proprietary credentials or bypass auth.

## Reviewed sources (local clones)
- `kbirger/ha-smarter-integration` (MIT, archived) — `smarter-reborn-research/kbirger_ha-smarter-integration/LICENSE`
  - Reviewed: config flow pattern, entity/coordinator structure, use of external `smarter-client` (`smarter-client==0.2.4`), cloud-push model.
  - Not reused: any credentials/tokens, any live control commands.
- `kbirger/smarter-client` — requested clone failed in this environment (404 on master/main/develop via codeload). Source code not available locally; upstream package referenced by manifest only.
- `gtgaute/ha-smartercoffee` (Apache-2.0) — `smarter-reborn-research/gtgaute_ha-smartercoffee/LICENSE`
  - Reviewed: 1st-gen Smarter Coffee local TCP/UDP 2081 protocol approach.
  - Not applicable to Coffee V2 / iKettle V3 Electric Imp devices; no code copied.
- `drublin/SmartKettle-ESPHome` (GPL-3.0) — `smarter-reborn-research/drublin_SmartKettle-ESPHome/LICENSE`
  - Reviewed as hardware-retrofit reference only (invasive). No code copied into MIT integration.
- `electricimp/BluetoothBlinkUp` (MIT) — `smarter-reborn-research/electricimp_BluetoothBlinkUp/LICENSE`
  - Reviewed: BLE BlinkUp concept/structure; requires Electric Imp BlinkUp SDK + enrollment tokens/plan ID.

## License note
Smarter Reborn integration code in this folder is MIT-licensed. Do not import GPL code into this component; keep invasive-retrofit references as documentation links only.
