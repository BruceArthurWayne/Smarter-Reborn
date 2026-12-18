# Smarter Reborn · investigation · 18 December 2026

**Result:** no stock appliance has been restored. The new software can collect network evidence. There is no verified live appliance telemetry, original snapshot or safe control path. Neither presence in the app nor a responsive address proves current delivery.

## What was available

The host path supplied by the owner maps to `<workspace>/smarter-reborn` in the working container. Only the container path was accessible. There was no `.git` history in the working copy, Docker socket, host app-data mount, current SQLite database or live container log access. The database visible in the candidate sandbox is synthetic. The original source, previous deployment candidate and launcher were archived together in a private directory before editing, then gzip and SHA-256 checks passed. The existing installation was left alone. This review is an isolated sibling directory named `smarter-reborn-evidence`.

| Build evidence | Interpretation |
|---|---|
| Owner's successful live diagnostic | v0.4.1 image, 8080 private listener, no host publication, bridge network, 30 s poll, one server service, dedicated nested data mount and valid SQLite header. Last known state; this session could not re-inspect it. |
| Original local source | v0.4.1, different from public GitHub; old embedded address inventory and read-only diagnostic adapters. |
| [Public history](https://github.com/BruceArthurWayne/Smarter-Reborn/commits/main/) | HEAD `ea5ecdd3` on Dec 18 added contributor guidance. `d84c300e` on Dec 15 addressed a reserved external port. The README describes 0.2.1 simulation only. No common local Git ancestry established. |
| Prior private builds | 0.5.0 review and SSH candidate have different asset hashes. Building the package did not prove it ran. |
| This folder | 0.5.1 evidence build, tested locally only. |

## Live checks from this workspace

- The Smarter Reborn homepage, health and JavaScript requests each produced an HTTP 302 Umbrel authentication redirect. This confirms an authentication boundary. No app bytes were returned, so the live version and served hashes remain unknown. No login interception or direct external backend access was attempted.
- The previously saved kettle address replied to repeated ICMP checks. No current hardware match was visible, and reverse DNS supplied no model or saved hardware match. Only one neighbour was visible in this namespace. The previous project report also noted a single ARP row. The reported 63 LAN responders are not 63 appliance candidates.
- The bridge returned HTTP 401 Digest. HA's API returned 401. The router homepage redirected (307). No account credentials were supplied or read. No router lease list, authenticated bridge associations or HA registry was available here.
- Eight seconds of passive mDNS and SSDP reception produced no matching announcements. Neither multicast nor client hardware addresses are guaranteed to cross a routed container boundary. No conclusion about power or Wi-Fi follows.
- See [cloud findings](CLOUD-STATUS.md) for separate server evidence. The kettle and camera's app entries may be historical. The coffee account warning warrants owner-side support review; it does not establish that Wi-Fi succeeded on the most recent attempt.

## Subsequent host confirmation (owner-provided)

The active `smarter-reborn_server_1` container with image `smarter-reborn:v0.4.1` is **running, healthy, zero restarts**. Docker shows `18080/tcp`. This can be an image `EXPOSE` declaration; the earlier environment reported 8080. Neither establishes the socket in use. The dashboard's HTTP 302 is consistent with the observed authentication challenge. Home Assistant returned 200 from the host, establishing network availability. Its protected API challenge from this workspace is compatible with that result. **Integration installation remains unverified.** The old `smarter-reborn-v03-test` exited normally (0); leave it alone.

The 0.5.1 preflight now reads listening socket entries from the server's own network namespace, requires exactly one expected listener, requests its health document and served files, compares file hashes against the four builds and checks the runtime filesystem. It reports matches before switching. An unrecognised source tree might contain partial changes. A tag or a healthy status cannot establish whether 0.5.0 files are present.

## Why an earlier update could fail

The original updater printed 18080 as an expectation but its check accepted **both** 8080 and 18080. The original Python fallback was 8080; newer templates specified 18080. The printed discrepancy alone cannot explain failed installation. A mismatched active upstream/listener pair can cause gateway failures. The owner reported 8080; the deployment templates here preserve it. The standalone development server defaults to loopback with its own development port, and health now reports the actual bound port.

The original updater searched for a Docker proxy by environment. [Umbrel app-script](https://github.com/getumbrel/umbrel/blob/master/packages/umbreld/source/modules/apps/legacy-compat/app-script) can remove app_proxy when rendering the runtime layer and supply [umbreld's native gateway](https://github.com/getumbrel/umbrel/blob/master/packages/umbreld/source/modules/app-gateway/app-gateway.ts) via app-gateway.json. A server-only project is consistent with this. Exact ownership still needs host evidence. Another concrete failure: the old smoke check used GET for the POST-only `/api/cloud`, which returns 404 in the original handler. That could trigger rollback even with a healthy backend. The earlier updater also checked an exact navigation count. No logs establish which guard actually fired.

## Read-only host tool

`scripts/inspect_host.py` (also packaged as `Smarter-Reborn-Inspect.pyz`) is a separate read-only tool, not an installer. Run it on the Umbrel host using Python 3 with local Docker access. It checks the existing server's loopback health and served assets, compares on-disk code and returned bytes with four local source fingerprints, counts recent log lines matching errors and reads device/observation fields with SQLite `mode=ro`. It never reads the settings table or emits raw logs. A build variable match alone does not identify a source revision. Unavailable Docker access is reported explicitly.

Optional local inputs: `--leases` takes a CSV with headers `mac,hostname` containing **current** DHCP assignments; `--registry` accepts only a HA `core.device_registry` file; `--labels` takes verified `model,mac` rows using `ikettle`, `coffee` or `fridgecam`. Do not use HA credential or config-entry files. `--network-only` skips Docker entirely. Identifiers remain local in memory, and output contains aggregate results and model hints only. Protect the original files. No address is written to the application. Historical database mappings may be inaccurate; verify physical labels independently.

Review the counts, then privately compare one label to one lease and the corresponding bridge association. Repeat separately for each appliance. Check the lease time, router clock and HA history. Never disconnect, unpair or reset devices for this exercise. A sleeping camera may be absent. A matching device-originated timestamp or authorised observation of new data is needed before claiming recovery.
