import os
from evidence import confidence, mac_key
import platform
import re
import socket
import subprocess
import time
import ipaddress
import concurrent.futures
from typing import Any, Dict, List, Optional, Tuple

# Known Smarter-related MACs (exact matches only; no guessing).
KNOWN_MACS = {}

SMARTER_PORT_HINTS = {
    2081: "Smarter legacy binary protocol (Coffee 1st gen / iKettle 2.0 family) - connect probe only",
}


def _run(cmd: List[str], timeout: float = 3.0) -> Tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout or "", p.stderr or ""
    except Exception as e:
        return -1, "", type(e).__name__


def ping(ip: str, timeout_s: float = 1.0) -> Dict[str, Any]:
    """Real ICMP ping using system ping. Returns reachable + latency_ms when parseable."""
    timeout_int = max(1, int(round(timeout_s)))
    cmd = ["ping", "-c", "1", "-W", str(timeout_int), ip]
    started = time.time()
    rc, out, err = _run(cmd, timeout=timeout_s + 1.5)
    elapsed_ms = (time.time() - started) * 1000.0
    latency = None
    m = re.search(r"time[=<]([0-9.]+)\s*ms", out)
    if m:
        try:
            latency = float(m.group(1))
        except ValueError:
            latency = None
    return {
        "ip": ip,
        "reachable": rc == 0 if rc in (0,1) and not err.strip() else None,
        "latency_ms": latency if latency is not None else (elapsed_ms if rc == 0 else None),
        "diagnostic": "probe unavailable" if rc not in (0,1) or err.strip() else None,
    }


def read_arp_table() -> List[Dict[str, str]]:
    """Parse system ARP/neigh table. Real data only."""
    entries: List[Dict[str, str]] = []
    rc, out, _ = _run(["ip", "neigh", "show"], timeout=2.0)
    if rc == 0 and out.strip():
        for line in out.splitlines():
            m = re.search(r"^(\S+)\s+.*?lladdr\s+([0-9a-fA-F:]{17})\s+(\S+)", line)
            if m:
                entries.append({"ip": m.group(1), "mac": m.group(2).upper(), "state": m.group(3)})
            else:
                m2 = re.match(r"^(\S+)\s+.*\s+(FAILED|INCOMPLETE)", line)
                if m2:
                    entries.append({"ip": m2.group(1), "mac": "", "state": m2.group(2)})
        return entries

    rc, out, _ = _run(["arp", "-a"], timeout=2.0)
    if rc == 0 and out.strip():
        for line in out.splitlines():
            m = re.search(r"\(([^)]+)\)\s+at\s+([0-9a-fA-F:]{17})", line)
            if m:
                entries.append({"ip": m.group(1), "mac": m.group(2).upper(), "state": "UNKNOWN"})
    return entries


def normalize_mac(mac: str) -> str:
    key = mac_key(mac)
    return ":".join(key[i:i+2] for i in range(0,len(key),2))


def tcp_probe(ip: str, port: int, timeout: float = 0.6) -> Dict[str, Any]:
    """Non-invasive TCP connect probe. No payload sent."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    started = time.time()
    try:
        s.connect((ip, port))
        return {"ip": ip, "port": port, "open": True, "latency_ms": (time.time() - started) * 1000.0, "error": None, "hint": SMARTER_PORT_HINTS.get(port)}
    except Exception as e:
        return {"ip": ip, "port": port, "open": False, "latency_ms": None, "error": str(e)[:200], "hint": SMARTER_PORT_HINTS.get(port)}
    finally:
        try:
            s.close()
        except Exception:
            pass


LAN = ipaddress.ip_network(os.environ['SMARTER_LAN']) if os.getenv('SMARTER_LAN') else None
SERVICES = {}


def local_address(ip):
    try:
        address = ipaddress.ip_address(ip)
        return (address.version == 4 and any(address in ipaddress.ip_network(net)
                for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
                and (LAN is None or address in LAN))
    except ValueError:
        return False


def scan_known_devices(known_ips: List[str]) -> Dict[str, Any]:
    """Actively probe known IPs and read ARP. Real network operations only."""
    def check(ip):
        label, port = SERVICES.get(ip, ("", None))
        return {"ip": ip, "label": label, "ping": ping(ip),
                "port_probes": [tcp_probe(ip, p) for p in ([port] if port else [80, 443, 2081, 8080])]}

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check, dict.fromkeys(ip for ip in known_ips if local_address(ip))))
    arp = read_arp_table()
    arp_by_ip = {e["ip"]: e for e in arp if e.get("ip")}
    arp_by_mac = {normalize_mac(e["mac"]): e for e in arp if e.get("mac")}

    for result in results:
        arp_entry = arp_by_ip.get(result["ip"], {})
        mac = normalize_mac(arp_entry.get("mac", "")) if arp_entry.get("mac") else None
        known_match = KNOWN_MACS.get(mac)
        confidence, classification_reason = confidence_for_evidence(
            reachable=result["ping"].get("reachable", False), mac=mac,
            known_match=known_match, manually_labelled=bool(result.get("label")),
        )
        result.update(arp=arp_entry or None, mac=mac, known_match=known_match,
                      confidence=confidence, classification_reason=classification_reason)

    mac_matches = []
    for mac, meta in KNOWN_MACS.items():
        e = arp_by_mac.get(normalize_mac(mac))
        if e:
            mac_matches.append({"mac": mac, "arp": e, "meta": meta})

    return {
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "arp_entries": arp,
        "known_ip_results": results,
        "known_mac_matches": mac_matches,
        "notes": [
            "Discovery uses real ARP table reads and ICMP ping probes.",
            "TCP connect probes send no payload and are used only to detect listening services.",
            "No device control commands are sent.",
        ],
    }


def scan_subnet(subnet: str, ports: Optional[List[int]] = None, max_hosts: int = 256) -> Dict[str, Any]:
    """Gentle subnet scan: ICMP ping sweep + optional TCP connect probes (no payload).
    Intended for identifying candidate Smarter devices on the local LAN.
    """
    ports = ports or [2081]
    net = ipaddress.ip_network(subnet, strict=False)
    if not LAN or not local_address(str(net.network_address)) or net.num_addresses > max_hosts or net.version != 4 or not net.subnet_of(LAN) or ports != [2081]:
        raise ValueError("Discovery is restricted to the configured LAN and legacy port.")
    hosts = [str(ip) for ip in net.hosts()][:max_hosts]

    def ping_one(ip: str):
        r = ping(ip, timeout_s=1.0)
        return r if r.get("reachable") else None

    alive: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as ex:
        for res in ex.map(ping_one, hosts):
            if res:
                alive.append({"ip": res["ip"], "latency_ms": res.get("latency_ms")})
    alive.sort(key=lambda x: list(map(int, x["ip"].split("."))))

    # Probe interesting ports only on alive hosts (connect, no payload)
    open_findings: List[Dict[str, Any]] = []
    def probe_one(ip: str, port: int):
        r = tcp_probe(ip, port, timeout=0.5)
        return r if r.get("open") else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=100) as ex:
        futs = [ex.submit(probe_one, a["ip"], p) for a in alive for p in ports]
        for f in concurrent.futures.as_completed(futs):
            r = f.result()
            if r:
                open_findings.append(r)
    open_findings.sort(key=lambda x: (list(map(int, x["ip"].split("."))), x["port"]))

    arp = read_arp_table()
    arp_by_ip = {e["ip"]: e for e in arp if e.get("ip")}
    # attach arp/mac where visible (only works for L2-adjacent neighbors)
    for a in alive:
        e = arp_by_ip.get(a["ip"])
        if e and e.get("mac"):
            a["mac"] = e["mac"]
            a["arp_state"] = e.get("state")
        a["confidence"], a["classification_reason"] = confidence_for_evidence(
            reachable=True, mac=a.get("mac"))

    return {
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "subnet": str(net),
        "alive_count": len(alive),
        "alive_hosts": alive,
        "open_port_findings": open_findings,
        "notes": [
            "Subnet scan uses ICMP ping and TCP connect probes only (no payloads).",
            "Port 2081 is a fingerprint hint for Smarter Coffee 1st gen / iKettle 2.0 family; not proof.",
            "ARP/MAC visibility depends on L2 adjacency; routed hosts may not appear in ARP.",
            "No device control commands are sent.",
        ],
    }


def identify_device(ip: Optional[str], mac: Optional[str]) -> Optional[Dict[str, Any]]:
    if mac:
        meta = KNOWN_MACS.get(normalize_mac(mac))
        if meta:
            return {**meta, "mac": normalize_mac(mac), "ip": ip}
    return None


def confidence_for_evidence(*, reachable: bool, mac: Optional[str] = None,
                            known_match: Optional[Dict[str, Any]] = None,
                            manually_labelled: bool = False) -> Tuple[str, str]:
    """Classify evidence without turning reachability into device identity."""
    known = mac and normalize_mac(mac) in KNOWN_MACS
    return confidence(reply=reachable,observed=mac,expected=mac if known else None,
                      manual=manually_labelled)
