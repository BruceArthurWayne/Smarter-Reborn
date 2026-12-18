#!/usr/bin/env python3
"""Read-only authenticated diagnostics for Linksys router and ESP32 bridge.

SAFETY:
- Read-only only. No Set/Update/Reboot/FactoryReset actions.
- Loads credentials from local .secrets/credentials.json (chmod 600).
- Never prints passwords/tokens.
- Prompts nothing; use scripts/prompt_credentials.py first.

Usage:
  python3 scripts/auth_diag.py --router --bridge
"""
from __future__ import annotations
import argparse, json, os, sys, urllib.request, urllib.error, base64, hashlib, time, re
from typing import Any, Dict, List

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CREDS_PATH = os.path.join(ROOT, '.secrets', 'credentials.json')

# Read-only JNAP actions (GET-like diagnostics via POST as required by JNAP)
# Note: some actions may not exist on every Linksys model; errors are captured, not fatal.
ROUTER_READ_ACTIONS = [
    "http://linksys.com/jnap/core/GetDeviceInfo",
    "http://linksys.com/jnap/devicelist/GetDevices",
    "http://linksys.com/jnap/devicelist/GetDevices3",
    "http://linksys.com/jnap/networkconnections/GetNetworkConnections",
    "http://linksys.com/jnap/networkconnections/GetDHCPClientLeases",
    "http://linksys.com/jnap/router/GetWANStatus",
    "http://linksys.com/jnap/router/GetWANStatus3",
    "http://linksys.com/jnap/router/GetLANSettings",
    "http://linksys.com/jnap/router/GetIPv6Settings",
    "http://linksys.com/jnap/router/GetMACAddressCloneSettings",
    "http://linksys.com/jnap/wirelessap/GetWirelessAPSettings",
    "http://linksys.com/jnap/wirelessap/GetRadioInfo",
    "http://linksys.com/jnap/wirelessap/GetRadioInfo3",
    "http://linksys.com/jnap/guestnetwork/GetGuestRadioSettings",
    "http://linksys.com/jnap/guestnetwork/GetGuestNetworkSettings",
    "http://linksys.com/jnap/firewall/GetFirewallSettings",
    "http://linksys.com/jnap/parentalcontrol/GetParentalControlSettings",
    "http://linksys.com/jnap/ddns/GetDDNSStatus",
]
# Explicitly forbidden action name patterns (mutating verbs). "Settings"/"Reset*" read names are allowed
# only when they are known read-only Get* actions; we block by verb prefix/segment.
FORBIDDEN_VERBS = ('Set', 'Update', 'Reboot', 'FactoryReset', 'Reset', 'Delete', 'Create', 'Start', 'Stop', 'Enable', 'Disable')
# additional explicit allowlist guard: only Get* actions are permitted by default
def _is_forbidden_action(action: str) -> bool:
    tail = action.rsplit('/', 1)[-1]
    if tail.startswith('Get'):
        # block obvious dangerous Get? none expected; but keep guard simple
        return any(v.lower() in tail.lower() for v in ('FactoryReset', 'Reboot'))
    return True



def load_creds() -> Dict[str, str]:
    if not os.path.exists(CREDS_PATH):
        print(f"Missing credentials file: {CREDS_PATH}")
        print("Run: python3 scripts/prompt_credentials.py")
        sys.exit(2)
    return json.loads(open(CREDS_PATH).read())


def redacted(obj: Any) -> Any:
    # remove obvious secret-bearing keys
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            lk = k.lower()
            if any(s in lk for s in ['password', 'passphrase', 'token', 'secret', 'privatekey', 'psk']):
                out[k] = '[REDACTED]'
            else:
                out[k] = redacted(v)
        return out
    if isinstance(obj, list):
        return [redacted(v) for v in obj]
    return obj


IDENTITY_KEYS = ('macaddress', 'ipaddress', 'hostname', 'host')


def _walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def _get_ci(d: Dict[str, Any], name: str) -> Any:
    for k, v in d.items():
        if k.lower() == name and v not in (None, ''):
            return v
    return None


def extract_device_records(obj: Any) -> List[Dict[str, Any]]:
    """Tolerantly extract device identity records from arbitrary JNAP/JSON reports.

    No schema assumptions: any object containing a MAC address and/or IP address
    contributes a record. Hostname is kept when present.
    """
    records: Dict[tuple, Dict[str, Any]] = {}
    for d in _walk(obj):
        mac = _get_ci(d, 'macaddress')
        ip = _get_ci(d, 'ipaddress')
        host = _get_ci(d, 'hostname') or _get_ci(d, 'host')
        if not (mac or ip):
            continue
        mac_n = str(mac).upper().replace('-', ':') if mac else None
        key = (mac_n or '', str(ip or ''))
        rec = records.get(key)
        if rec is None:
            records[key] = {'mac': mac_n, 'ip': ip, 'hostname': host, 'sources': 1}
        else:
            rec['hostname'] = rec['hostname'] or host
            rec['sources'] += 1
    return sorted(records.values(), key=lambda r: (r.get('mac') or '', r.get('ip') or ''))


def diff_device_records(old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare two device record lists (current vs historical baseline)."""
    def key(r: Dict[str, Any]) -> tuple:
        return (r.get('mac') or '', r.get('ip') or '')

    oldm = {key(r): r for r in old}
    newm = {key(r): r for r in new}
    return {
        'added': [newm[k] for k in newm if k not in oldm],
        'removed': [oldm[k] for k in oldm if k not in newm],
        'common_count': sum(1 for k in newm if k in oldm),
    }


def jnap_request(router_ip: str, password: str, action: str, data: Dict[str, Any] | None = None, username: str = 'admin') -> Dict[str, Any]:
    if _is_forbidden_action(action):
        return {"action": action, "error": "blocked_by_safety_filter_non_get_action"}
    url = f"http://{router_ip}/JNAP/"
    body = json.dumps(data or {}).encode()
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header('Content-Type', 'application/json; charset=UTF-8')
    req.add_header('X-JNAP-Action', action)
    req.add_header('X-JNAP-Authorization', f'Basic {base64.b64encode((f"{username}:{password}").encode()).decode()}')
    req.add_header('Accept', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read().decode('utf-8', errors='replace')
            return {"action": action, "http_status": r.status, "result": redacted(json.loads(raw))}
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', errors='replace') if hasattr(e,'read') else ''
        try:
            parsed = redacted(json.loads(raw)) if raw else None
        except Exception:
            parsed = raw[:500]
        return {"action": action, "http_status": e.code, "error": str(e)[:200], "result": parsed}
    except Exception as e:
        return {"action": action, "error": str(e)[:300]}


def router_diag(router_ip: str, password: str, username: str = 'admin') -> Dict[str, Any]:
    out = {"target": router_ip, "type": "linksys_jnap_readonly", "checked_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "actions": []}
    for action in ROUTER_READ_ACTIONS:
        out["actions"].append(jnap_request(router_ip, password, action, username=username))
    return out


def digest_get(url: str, username: str, password: str) -> Dict[str, Any]:
    # minimal digest auth GET
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'openblinkup-readonly'})
        urllib.request.urlopen(req, timeout=5)
        return {"url": url, "ok": True, "status": 200}
    except urllib.error.HTTPError as e:
        if e.code != 401 or 'WWW-Authenticate' not in e.headers:
            body = e.read(500).decode('utf-8','ignore') if hasattr(e,'read') else ''
            return {"url": url, "ok": False, "status": e.code, "body_preview": body[:300]}
        auth = e.headers['WWW-Authenticate']
        # parse digest
        m = {k.lower(): v for k,v in re.findall(r'(\w+)="([^"]+)"', auth)}
        realm = m.get('realm','')
        nonce = m.get('nonce','')
        qop = m.get('qop','auth').split(',')[0]
        opaque = m.get('opaque','')
        uri = urllib.request.urlparse(url).path or '/'
        nc = '00000001'
        cnonce = hashlib.md5(str(time.time()).encode()).hexdigest()[:16]
        ha1 = hashlib.md5(f"{username}:{realm}:{password}".encode()).hexdigest()
        ha2 = hashlib.md5(f"GET:{uri}".encode()).hexdigest()
        resp = hashlib.md5(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}".encode()).hexdigest()
        hdr = f'Digest username="{username}", realm="{realm}", nonce="{nonce}", uri="{uri}", response="{resp}", qop={qop}, nc={nc}, cnonce="{cnonce}"'
        if opaque:
            hdr += f', opaque="{opaque}"'
        req2 = urllib.request.Request(url, headers={'User-Agent':'openblinkup-readonly','Authorization':hdr})
        try:
            with urllib.request.urlopen(req2, timeout=8) as r:
                body = r.read(20000).decode('utf-8','ignore')
                try:
                    parsed = redacted(json.loads(body))
                except Exception:
                    parsed = body[:2000]
                return {"url": url, "ok": True, "status": r.status, "data": parsed}
        except urllib.error.HTTPError as e2:
            body = e2.read(1000).decode('utf-8','ignore') if hasattr(e2,'read') else ''
            return {"url": url, "ok": False, "status": e2.code, "body_preview": body[:300]}
    except Exception as e:
        return {"url": url, "ok": False, "error": str(e)[:300]}


def bridge_diag(bridge_ip: str, username: str, password: str) -> Dict[str, Any]:
    base = f"http://{bridge_ip}:8080"
    paths = ['/', '/api/status', '/api/wifi', '/api/clients', '/api/system', '/api/info', '/status', '/wifi', '/clients']
    out = {"target": bridge_ip, "type": "esp32_bridge_readonly", "checked_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "probes": []}
    for p in paths:
        out["probes"].append(digest_get(base + p, username, password))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--router', action='store_true')
    ap.add_argument('--bridge', action='store_true')
    ap.add_argument('--router-ip', required=True)
    ap.add_argument('--bridge-ip', required=True)
    ap.add_argument('--out', default='')
    ap.add_argument('--baseline', default='', help='Previous redacted report JSON to diff device records against')
    args = ap.parse_args()
    creds = load_creds()
    report = {"generated_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "read_only": True}
    if args.router:
        pw = creds.get('router_password') or ''
        user = creds.get('router_username') or 'admin'
        if not pw:
            print('Missing router password in .secrets/credentials.json (key: router_password).')
            print('Run: python3 scripts/prompt_credentials.py')
            sys.exit(2)
        report['router'] = router_diag(args.router_ip, pw, user)
    if args.bridge:
        user = creds.get('bridge_username') or 'admin'
        pw = creds.get('bridge_password') or ''
        if not pw:
            print('Missing bridge password in .secrets/credentials.json (key: bridge_password).')
            print('Run: python3 scripts/prompt_credentials.py')
            sys.exit(2)
        report['bridge'] = bridge_diag(args.bridge_ip, user, pw)
    if args.baseline:
        if os.path.exists(args.baseline):
            try:
                old = json.loads(open(args.baseline).read())
                old_recs = extract_device_records(old)
                new_recs = extract_device_records(report)
                report['device_record_diff'] = diff_device_records(old_recs, new_recs)
                report['device_record_count'] = len(new_recs)
                d = report['device_record_diff']
                print(f"Baseline diff: added={len(d['added'])} removed={len(d['removed'])} common={d['common_count']}", file=sys.stderr)
            except Exception as e:
                print(f"Baseline compare failed (report still saved): {str(e)[:200]}", file=sys.stderr)
        else:
            print(f"Baseline not found: {args.baseline} (saving current report only).", file=sys.stderr)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, 'w') as f: f.write(text)
        print(f'Wrote report to {args.out} (review for redaction before sharing).')
    else:
        print(text)

if __name__ == '__main__':
    main()
