# Cloud status · 18 December 2026

**Electric Imp reported its production fleet operational. Smarter's own end-to-end service is unverified and has a history of serious disruption.** There is insufficient evidence for permanent discontinuation, outstanding bills, a particular account suspension or a firmware defect.

## Direct observations

| Public host or service | Evidence from the workspace | What it establishes |
|---|---|---|
| [Electric Imp public summary](https://status.electricimp.com/api/v2/summary.json) | Status updated 17:09 UTC; all six listed components operational including Production Imp Servers; no current incidents | A platform-level report only. An individual product can still fail. |
| Electric Imp API and historical Smarter Appspot host | Verified TLS; root HEAD returned 404 on each | Hosts reachable; root is not a product API test. |
| Historical Smarter Firebase host | Verified TLS; root HEAD 405 | Endpoint answered; no database data, credentials, user paths or writes requested. |
| Google Identity Toolkit | DNS and TLS successful | No sign-in tested. |
| Smarter shop domains | Verified TLS; HEAD 403 in this environment. Product pages were readable by public GET. | Method/client-dependent web access. No evidence of device authentication. |
| Smarter support subdomain | TLS handshake alert, reproduced | A specific support-site access failure. Not evidence that appliances reject certificates. Verification remained enabled. |
| Candidate API subdomain under smarter.am | Resolver error | Exact endpoint not established; this result cannot diagnose appliance traffic. |
| Electric Imp developer portal | Redirect/challenge, no verified SDK download | Current entitlement and SDK availability unresolved. |

The new optional check contacts fixed public hosts without device or account information. It checks certificate validation and separately validates the component name, report timestamp and status enum. An old status feed, HTML or an empty response is not accepted as healthy. Tests from Umbrel cannot establish an appliance's DNS, internet access, firmware clock or certificate store.

## Historical and conflicting evidence

- [HA discussion](https://community.home-assistant.io/t/custom-component-smarter-kettle-and-coffee/742064), especially [post 96](https://community.home-assistant.io/t/custom-component-smarter-kettle-and-coffee/742064/96): Alexa/app-like requests or stored state can appear successful without downstream delivery. The author observed stale Firebase data. Later posts include a report of a claimed service return and continued hardware-conversion efforts. No independent recovery proof for these units.
- [Issue 91](https://github.com/kbirger/ha-smarter-integration/issues/91) includes the maintainer's failure report and a user's Jan 8 reproduction of correspondence mentioning intermittent legacy connectivity. [The integration](https://github.com/kbirger/ha-smarter-integration) was subsequently archived. These are community reports, not an official final shutdown announcement.
- [Manufacturer contact](https://www.smarter.am/pages/contact-us), public product pages and sitemap checks did not establish a current vendor status guarantee or formal termination. [IFTTT](https://ifttt.com/smarter) still describes actions and triggers, but no live transaction was attempted. Reddit requests returned 403. No Reddit claim is treated as verified.

## Isolate the failed layer

1. **Wi-Fi:** use the access point's authenticated association list. No association could mean sleep, range, security compatibility or unsuccessful optical configuration. The server alone cannot distinguish them.
2. **DHCP:** compare current association and lease times against a verified hardware label. An old lease is not live presence. An associated device lacking an address needs network diagnosis before cloud work.
3. **Internet and DNS:** use existing per-client router/bridge logs if available. Distinguish DNS response failure, timeouts and missing outbound connectivity. Do not change DNS, firewall, TLS or router rules.
4. **Cloud or certificate:** correlate device-originated errors with platform incident time and vendor status. An HTTP error on an arbitrary root or a support-page TLS error is inconclusive.
5. **Account and firmware:** preserve the existing app session. Compare last original sensor/image time and registration errors. Only the vendor or authorised owner can resolve account binding. Firmware incompatibility needs a documented version and product-specific evidence. No updates or resets.
