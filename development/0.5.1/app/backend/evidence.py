"""Read-only correlation. Never pair, infer identity from IP, or expose raw records."""
from collections import Counter
import ipaddress
import re
import select
import socket
import time

MODELS = {
    "ikettle": r"\b(?:smket01|ikettle(?: 3)?)\b",
    "coffee": r"\b(?:smc01|smarter coffee(?: 2)?)\b",
    "fridgecam": r"\b(?:sfc01|fridgecam)\b",
}
SOURCES = {"arp","dhcp","ha","history","mdns","ssdp","label","dns"}


def mac_key(value):
    key = re.sub("[:-]", "", str(value or "")).upper()
    if not re.fullmatch("[0-9A-F]{12}", key) or key == "0"*12 or int(key[:2],16)&1:
        return ""
    return key


def hints(text):
    name = re.sub("[^a-z0-9]+"," ", str(text).lower()[:1024])
    return {model for model, pattern in MODELS.items() if re.search(pattern,name)}


def confidence(*,reply=None,observed=None,expected=None,labels=(),manual=False,offline=False):
    actual, saved = mac_key(observed), mac_key(expected)
    if saved and actual and saved != actual:
        return "UNIDENTIFIED", "Hardware address conflict"
    if len(set(labels)) > 1:
        return "UNIDENTIFIED", "Conflicting model evidence"
    if actual and saved == actual:
        if offline and reply is False:
            return "OFFLINE", "Known address; repeated missed checks, power state unknown"
        return "CONFIRMED", "Exact saved hardware match; registration unknown"
    if labels and (actual or manual):
        return "PROBABLE", "Model hint with supporting local evidence"
    if labels or manual or actual.startswith("0C2A69"):
        return "POSSIBLE", "Name, label or Electric Imp prefix alone is inconclusive"
    return "UNIDENTIFIED", "No appliance-specific evidence"


def correlate(records, saved):
    """Join only by exact hardware. Do not merge different leases using a shared address."""
    groups = {}
    for index,row in enumerate(records):
        source = row.get("source")
        if source not in SOURCES:
            continue
        mac = mac_key(row.get("mac"))
        group = groups.setdefault(mac or index, {"sources":set(),"models":set()})
        group["sources"].add(source)
        group["models"].update(hints(row.get("name","")))
    counts = Counter()
    candidates = []
    for key, group in groups.items():
        observed = key if isinstance(key,str) else ""
        matches = {k for k,v in saved.items() if k in MODELS and observed and mac_key(v)==observed}
        models = matches | group["models"]
        # Historical records never confirm current presence by themselves.
        live = bool(group["sources"] & {"arp","dhcp"})
        rank, why = confidence(observed=observed, expected=observed if matches and live else "",
                               labels=models,manual="label" in group["sources"])
        counts[rank] += 1
        if rank != "UNIDENTIFIED" or models:
            candidates.append({"model":next(iter(models)) if len(models)==1 else "unknown",
                               "sources":sorted(group["sources"]),"confidence":rank,"reason":why})
    return {"counts":dict(counts),"candidates":candidates[:100]}


def listen(seconds=5):
    """Receive unsolicited announcements only. Do not query or dereference URLs."""
    sockets = {}
    found = set()
    try:
        for source, group, port in (("mdns","224.0.0.251",5353),("ssdp","239.255.255.250",1900)):
            sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                sock.bind(("",port))
                sock.setsockopt(socket.IPPROTO_IP,socket.IP_ADD_MEMBERSHIP,
                                socket.inet_aton(group)+socket.inet_aton("0.0.0.0"))
                sockets[sock] = source
            except OSError:
                sock.close()
        end = time.monotonic()+min(20,max(1,seconds))
        while sockets and time.monotonic()<end and len(found)<128:
            for sock in select.select(list(sockets),[],[],max(0,end-time.monotonic()))[0]:
                packet, peer = sock.recvfrom(4096)
                if not ipaddress.ip_address(peer[0]).is_private:
                    continue
                if sockets[sock]=="mdns":
                    if len(packet)<12 or not packet[2]&128:
                        continue
                elif not packet.startswith(b"NOTIFY "):
                    continue
                for model in hints(packet.decode("ascii","replace")):
                    found.add((peer[0],sockets[sock],model))
        return [{"source":s,"name":{"coffee":"smc01","ikettle":"smket01","fridgecam":"sfc01"}[m]}
                for _,s,m in found], sorted(sockets.values())
    finally:
        for sock in sockets:
            sock.close()
