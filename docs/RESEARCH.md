# Research log · 15 December 2026

Public documentation and repository review only. No sign-ins, device calls, endpoint tests, scans, DNS changes or packet collection. Historical client code establishes what one client used, not current availability.

## What previous projects establish

| Source | Finding and design consequence |
| --- | --- |
| [kbirger/ha-smarter-integration](https://github.com/kbirger/ha-smarter-integration) and [manifest](https://github.com/kbirger/ha-smarter-integration/blob/main/custom_components/smarter/manifest.json) | Archived, MIT. Despite the name, only V3 kettle was supported. Its cloud-push dependency was smarter-client 0.2.4. Preserve temperature and base presence as simulated readings only. |
| [PyPI release](https://pypi.org/project/smarter-client/0.2.4/) and [kbirger/smarter-kettle-client](https://github.com/kbirger/smarter-kettle-client) | MIT. The PyPI homepage leads to the client source. Its historical service names are useful evidence, not supported public APIs. |
| [tocsoft/SmarterDevicesBridge](https://github.com/tocsoft/SmarterDevicesBridge) and [nanab/smartercoffee](https://github.com/nanab/smartercoffee) | Local communication precedents. The bridge explicitly targets iKettle 2.0. Neither reference establishes the same protocol for the requested coffee revision or V3 kettle. |
| [Issue 91](https://github.com/kbirger/ha-smarter-integration/issues/91) and [rchiechi hardware conversion](https://github.com/rchiechi/ikettle_to_esphome) | Community reports of service failures and Electric Imp involvement. Hardware replacement falls outside this project. Reports do not establish a permanent outage or its commercial cause. |

These are references only. Code, graphics, secrets, fixtures and upstream licences were not imported or modified. MIT here covers original contributions. Before any reuse, record the exact revision and licence, retain required copyright and permission notices, and exclude material with unclear permission. Home Assistant and Docker base images remain separate projects under their own terms.

## Europe and the account path

The historical [identity client](https://github.com/kbirger/smarter-kettle-client/blob/main/smarter_client/domain/identity_toolkit_client.py) references `identitytoolkit.googleapis.com`. The [data client](https://github.com/kbirger/smarter-kettle-client/blob/main/smarter_client/domain/smarter_client.py) references `smarter-live.firebaseio.com`. No API keys or account paths are reproduced.

[Firebase's location table](https://firebase.google.com/docs/database/locations) associates that database suffix with us-central1. Its Belgium format is `<database>.europe-west1.firebasedatabase.app`. This does not establish a Smarter instance in Belgium or determine where other services run. The [V3 model](https://github.com/kbirger/smarter-kettle-client/blob/main/smarter_client/managed_devices/kettle_v3.py) has a region setting, which does not identify a server. No separate European hostname was verified.

An older app reportedly connected after selecting Europe. Distinguish four observations in any future report — app opens, account signs in, a saved appliance appears, and a fresh reading changes. Only the last provides evidence of current telemetry. Record app version, region label and approximate time, omitting personal details. Cached data and app-version changes are competing explanations.

## Device path and Wi-Fi

[Electric Imp documents](https://developer.electricimp.com/troubleshooting/deviceserver) a device-initiated connection with TLS and certificate exchange. [Agents](https://developer.electricimp.com/resources/interactive) mediate communication with devices. A functional account service alone cannot establish that an appliance still has an active agent. The precise link from Smarter's database to an agent remains unverified.

[Historical platform discussion](https://confpad.io/conferences/iotsf-conference-2017/great-expectations-or-a-tale-of-two-kettles) links kettle and coffee products to Electric Imp. [Smarter support](https://smarterhelp.zendesk.com/hc/en-us/articles/360000566609-What-app-do-I-use-with-my-Smarter-iKettle-3rd-Generation) groups the two generations in the same app. Neither proves the exact implementation of every unit. [FridgeCam Wi-Fi guidance](https://smarterhelp.zendesk.com/hc/en-us/articles/360001264825-Unable-to-connect-to-my-FridgeCam) and [image guidance](https://smarterhelp.zendesk.com/hc/en-us/articles/360001326669-Some-of-my-images-are-not-coming-through) describe 2.4 GHz connectivity and snapshots. Its use of Electric Imp is unknown.

Wi-Fi association only establishes network membership. No documented read-only LAN interface was confirmed for these targets. Do not replay older socket protocols. Seek manufacturer documentation or already anonymised, permission-cleared example data before implementing an adapter.

## Workaround assessment

| Hypothesis | Limitation | Decision |
| --- | --- | --- |
| Phone VPN with a European exit | Can change the app's apparent origin. A separately connected appliance keeps its own path. Cannot restore a missing cloud agent. | No evidence to justify buying a VPN or changing routes |
| Alternative DNS resolver | Could affect a resolver-specific failure. Cannot supply the correct TLS identity, account service or agent. | No overrides, proxying or certificate changes |
| Local replacement | Requires a documented local status interface or a supported export | Keep the bridge synthetic. No impersonation or firmware work |

[HomeKit assessment](COMPATIBILITY.md) · [Experimental integration](LAB.md)
