"""
Electric Imp / Smarter cloud recovery diagnostics (EXPERIMENTAL, READ-ONLY).

Safety / scope:
- NO resets, NO firmware writes, NO enrollment overwrite, NO auth bypass.
- NO heater activation. NO real Wi-Fi password transmission.
- Only passive/explicitly user-provided checks: DNS/HTTPS HEAD/GET to public endpoints,
  optional authenticated Smarter login using credentials supplied at request time (never stored).
- Distinguishes "historical/cached cloud data" vs "live local telemetry" (local telemetry is
  NOT available for stock iKettle 3.0; we report that honestly).

This module does not claim control over Smarter or Electric Imp infrastructure.
"""
from __future__ import annotations

import json
import socket
import ssl
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from discovery import ping, read_arp_table, tcp_probe

# Public endpoints referenced by community projects / Smarter app-era integrations.
SMARTER_ENDPOINTS = [
    {"name": "smarter.am (marketing/site)", "url": "https://smarter.am/", "kind": "web"},
    {"name": "Smarter Firebase app (legacy)", "url": "https://smarter-live.appspot.com/", "kind": "cloud"},
    {"name": "Smarter Firebase signin page (legacy)", "url": "https://smarter-live.appspot.com/signin?client_id=ifttt%40smarter&redirect_uri=https%3A%2F%2Fifttt.com%2Fchannels%2Fsmarter%2Fauthorize&response_type=code&scope=ifttt&state=x", "kind": "auth"},
    {"name": "Smarter API host probe (legacy/unconfirmed)", "url": "https://api.smarter.am/", "kind": "cloud"},
]

# Electric Imp public status/docs endpoints (safe, public).
ELECTRIC_IMP_ENDPOINTS = [
    {"name": "Electric Imp status page", "url": "https://status.electricimp.com/", "kind": "status"},
    {"name": "Electric Imp developer docs", "url": "https://developer.electricimp.com/", "kind": "docs"},
    {"name": "Electric Imp BlinkUp troubleshooting", "url": "https://developer.electricimp.com/troubleshooting/blinkup", "kind": "docs"},
    {"name": "Electric Imp enrollment docs", "url": "https://developer.electricimp.com/manufacturing/enrollment", "kind": "docs"},
]


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _dns_lookup(host: str) -> Dict[str, Any]:
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        addrs = sorted({i[4][0] for i in infos if i and i[4]})
        return {"ok": True, "addresses": addrs[:10]}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200], "addresses": []}


def _http_probe(url: str, timeout: float = 6.0, method: str = "GET") -> Dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or ""
    dns = _dns_lookup(host) if host else {"ok": False, "error": "no host", "addresses": []}
    result: Dict[str, Any] = {
        "url": url,
        "host": host,
        "dns": dns,
        "ok": False,
        "status": None,
        "final_url": None,
        "server": None,
        "content_type": None,
        "note": None,
        "error": None,
    }
    if not dns.get("ok"):
        result["error"] = f"DNS lookup failed: {dns.get('error')}"
        return result

    req = urllib.request.Request(url, method=method, headers={"User-Agent": "SmarterReborn-RecoveryDiag/0.1"})
    try:
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read(2048)
            result.update({
                "ok": True,
                "status": getattr(resp, "status", None),
                "final_url": resp.geturl(),
                "server": resp.headers.get("Server"),
                "content_type": resp.headers.get("Content-Type"),
                "note": f"Received {len(body)} bytes (sample only).",
            })
            return result
    except urllib.error.HTTPError as e:
        # HTTPError is still a useful signal (endpoint exists/responds)
        body = b""
        try:
            body = e.read(1024)
        except Exception:
            pass
        result.update({
            "ok": True,
            "status": e.code,
            "final_url": getattr(e, "url", url),
            "server": (e.headers.get("Server") if e.headers else None),
            "content_type": (e.headers.get("Content-Type") if e.headers else None),
            "note": f"HTTP error response received ({len(body)} bytes sample). Endpoint reachable but returned error.",
            "error": str(e)[:200],
        })
        return result
    except Exception as e:
        result["error"] = str(e)[:300]
        return result


def probe_endpoints() -> Dict[str, Any]:
    smarter = [_http_probe(e["url"]) | {"name": e["name"], "kind": e["kind"]} for e in SMARTER_ENDPOINTS]
    imp = [_http_probe(e["url"]) | {"name": e["name"], "kind": e["kind"]} for e in ELECTRIC_IMP_ENDPOINTS]
    return {
        "checked_at": _now(),
        "smarter": smarter,
        "electric_imp": imp,
        "notes": [
            "Endpoint probes are passive HTTPS requests to public URLs only (no auth bypass).",
            "A reachable web endpoint does NOT prove Smarter device control APIs are live.",
            "Do not treat historical app/cloud responses as live kettle telemetry.",
        ],
    }


def local_imp_diagnostics(target_ip: str = "") -> Dict[str, Any]:
    ip = (target_ip or "").strip()
    arp = read_arp_table()
    arp_match = next((e for e in arp if e.get("ip") == ip), None)
    p = ping(ip, timeout_s=1.0)
    # Non-invasive TCP connect probes only; no payloads.
    ports = [tcp_probe(ip, port, timeout=0.6) for port in (80, 443, 2081, 31314)]
    return {
        "checked_at": _now(),
        "target_ip": ip,
        "ping": p,
        "arp": arp_match,
        "tcp_connect_probes": ports,
        "interpretation": [
            "ICMP reachable means the device is on the LAN (power/network path likely OK).",
            "No open local control port was observed on iKettle 3.0 stock firmware in prior tests (80/443/2081 closed).",
            "Electric Imp devices connect outbound to impCloud; absence of local ports is expected for stock firmware.",
            "This cannot prove impCloud enrollment health without vendor-side diagnostics.",
        ],
    }


def classify_data_source(*, has_local_live_telemetry: bool, cloud_response: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    # Honest classification only.
    if has_local_live_telemetry:
        return {"class": "live_local_telemetry", "confidence": "high", "reason": "Direct local device telemetry observed (not applicable to stock iKettle 3.0)."}
    if cloud_response and cloud_response.get("ok"):
        return {
            "class": "cloud_response_unverified_or_historical",
            "confidence": "low",
            "reason": "Cloud endpoint responded, but this project has no verified live Smarter kettle telemetry path. Treat as unverified/historical unless corroborated by real device behavior.",
        }
    return {"class": "no_live_telemetry", "confidence": "high", "reason": "No verified local telemetry path and no verified live cloud telemetry path."}


def smarter_auth_probe(contract: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    AUTHORISED-ONLY probe placeholder (no execution).
    - Does NOT accept/store/use passwords in this build.
    - Does NOT guess Firebase API keys or endpoints.
    - Exists to document the safe boundary for future authorised testing.

    Evidence (public): ha-smarter-integration/smarter-client used Smarter's legacy Firebase
    (smarter-live) sign-in flow; users reported password reset via Smarter 3.0 app / account linkage issues.
    A real auth test requires user-supplied, verified contract details and explicit user action outside logs.
    """
    return {
        "ok": False,
        "supported": False,
        "executed": False,
        "error": "Not executed. This build will not accept or transmit credentials, and will not guess Firebase API keys/endpoints.",
        "safe_next_step": "If you choose, test login via the official Smarter 3.0 app or a user-controlled script on your own machine with your own credentials; do not share credentials. Only vendor-documented/verified endpoints should be used.",
        "checked_at": _now(),
    }


def recovery_report(target_ip: str = "") -> Dict[str, Any]:
    endpoints = probe_endpoints()
    local = local_imp_diagnostics(target_ip)
    return {
        "generated_at": _now(),
        "target_ip": target_ip,
        "endpoints": endpoints,
        "local_imp_diagnostics": local,
        "data_source_classification": classify_data_source(has_local_live_telemetry=False, cloud_response=None),
        "genuine_live_telemetry_possible_now": False,
        "genuine_live_telemetry_reason": "Stock iKettle 3.0 (SMKET01, imp005) exposes no verified local telemetry/control API; Smarter cloud control path is vendor-dependent and not verified as live here.",
        "recovery_options": [
            {
                "option": "Official Smarter/Electric Imp BlinkUp (vendor app)",
                "type": "manufacturer_authorised",
                "status": "recommended_if_device_needs_reprovisioning",
                "notes": "Uses official app flow; requires vendor cloud/enrollment availability. No reset recommended for already-working device.",
            },
            {
                "option": "Vendor/manufacturer account-assisted migration (Smarter/Electric Imp)",
                "type": "manufacturer_authorised",
                "status": "requires_vendor_cooperation",
                "notes": "Only vendor can migrate production enrollment/ownership on impCloud.",
            },
            {
                "option": "Local availability monitoring only (Smarter Reborn)",
                "type": "verified_now",
                "status": "available",
                "notes": "Real LAN presence monitoring; no control/telemetry claims.",
            },
            {
                "option": "Hardware ESPHome conversion (ESP32)",
                "type": "fallback_hardware",
                "status": "not_performed",
                "notes": "Invasive, mains-voltage risk; only proven local-control path for iKettle 3.0 in community projects.",
            },
        ],
        "constraints": [
            "No resets performed.",
            "No credentials overwritten.",
            "No authentication bypass.",
            "No firmware modified.",
            "No heating elements activated.",
        ],
    }
