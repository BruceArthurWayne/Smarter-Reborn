"""Read-only local audit. No login, credential fields, device commands or changes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGED = sys.argv[0].endswith('.pyz')
if not PACKAGED:
    sys.path.insert(0,str(ROOT/"app/backend"))
from discovery import read_arp_table
from evidence import correlate, listen, mac_key
from kitchen import MODELS

CONTAINER = "smarter-reborn_server_1"
ASSETS = ("index.html","app.js","styles.css","kitchen.js","kitchen.css","snapshot.js","advanced.html")

# Run in the existing server. Use loopback only, with no proxy, redirects or credentials.
INSPECT = r'''
import hashlib,http.client,json,os,pathlib,re,sqlite3
configured=int(os.environ["SMARTER_PORT"])
if configured not in (8080,18080):raise ValueError()
listeners=set()
for table in ("/proc/net/tcp","/proc/net/tcp6"):
    path=pathlib.Path(table)
    if path.exists():
        for line in path.read_text().splitlines()[1:]:
            fields=line.split()
            if fields[3]=="0A":
                listeners.add(int(fields[1].rsplit(":",1)[1],16))
matches=list(listeners & {8080,18080})
if len(matches)!=1:raise ValueError()
port=matches[0]
def get(path):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=4)
    try:
        conn.request("GET",path)
        response=conn.getresponse()
        if response.status!=200:return None
        return response.read(2000000)
    finally:conn.close()
health=json.loads(get("/api/health"))
if health.get("service")!="smarter-reborn" or health.get("ok") is not True:raise ValueError()
version=health.get("version","")
if not re.fullmatch(r"\d+\.\d+\.\d+",version):raise ValueError()
result={"version":version,"listener":port,"configured":configured,"assets":{},"saved":{},"history":[]}
root=pathlib.Path("/app/app")
for name in ASSETS:
    path=root/"frontend"/name
    body=get("/" if name=="index.html" else "/"+name)
    result["assets"][name]=None if body is None else [
        hashlib.sha256(body).hexdigest(),path.is_file() and path.read_bytes()==body]
h=hashlib.sha256()
for p in sorted(root.rglob("*")):
    if p.suffix in (".py",".css",".html",".js"):
        h.update(str(p.relative_to(root.parent)).encode()+b"\0"+hashlib.sha256(p.read_bytes()).digest())
result["source"]=h.hexdigest()
result["build_matches"]=health.get("build_id")==os.getenv("SMARTER_BUILD_ID") and bool(os.getenv("SMARTER_BUILD_ID"))
db=sqlite3.connect("file:/data/smarter-reborn.db?mode=ro",uri=True,timeout=3)
for kind,mac in db.execute("SELECT adapter_type,mac FROM devices WHERE mac IS NOT NULL"):
    if kind in result["saved"]:result["saved"][kind]=None
    else:result["saved"][kind]=mac
for kind,mac in db.execute("SELECT DISTINCT d.adapter_type,o.mac FROM observations o JOIN devices d ON d.device_id=o.device_id WHERE o.mac IS NOT NULL AND o.reachable=1 LIMIT 100"):
    result["history"].append([kind,mac])
db.close()
print(json.dumps(result))
'''


def host(include_logs=True):
    prefix = ["docker","--context","default"]
    data = subprocess.run(prefix+["exec",CONTAINER,"python","-B","-c","ASSETS="+repr(ASSETS)+"\n"+INSPECT],
                          capture_output=True,timeout=50,check=True)
    info = json.loads(data.stdout)
    if PACKAGED:
        with zipfile.ZipFile(sys.argv[0]) as archive:
            reference = json.loads(archive.read("asset-hashes.json"))
    else:
        reference = json.loads((ROOT/"scripts/asset-hashes.json").read_text())
    matches = {}
    for name,result in info["assets"].items():
        matches[name] = {"served_matches_disk":result[1],
                         "matching_sources":[k for k,v in reference.items() if v.get(name)==result[0]]} if result else "not served"
    summary = {"version":info["version"],"listener":info["listener"],"configured":info["configured"],
               "build_matches_env":info["build_matches"],
               "matching_source_trees":[k for k,v in reference.items() if v["tree"]==info["source"]],
               "assets":matches}
    if include_logs:
        logs = subprocess.run(prefix+["logs","--tail","300",CONTAINER],capture_output=True,timeout=10)
        lines = (logs.stdout+logs.stderr).splitlines()
        summary["recent_error_lines"]=sum(bool(re.search(rb"traceback|exception|error|\b5\d\d\b",l,re.I)) for l in lines) if logs.returncode==0 else None
    names = {v:k for k,v in MODELS.items()}
    saved = {names[k]:v for k,v in info["saved"].items() if k in names}
    records = [{"source":"history","mac":mac,"name":names[k] if names[k]!="coffee" else "smc01"}
               for k,mac in info["history"] if k in names]
    return summary,saved,records


def read_records(leases=None,registry=None):
    if leases:
        with leases.open(encoding="utf-8-sig",newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"mac","hostname"}.issubset(reader.fieldnames or []):
                raise ValueError("Expected mac,hostname")
            for row in reader:
                if mac_key(row["mac"]):
                    yield {"source":"dhcp","mac":row["mac"],"name":row["hostname"]}
    if registry:
        for row in json.loads(registry.read_text())["data"]["devices"]:
            for kind,address in row.get("connections",[]):
                if kind=="mac" and mac_key(address):
                    yield {"source":"ha","mac":address,"name":" ".join(str(row.get(k,"")) for k in
                           ("name","name_by_user","manufacturer","model"))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--leases",type=Path,help="Current lease CSV: mac,hostname")
    parser.add_argument("--registry",type=Path,help="Local HA core.device_registry only")
    parser.add_argument("--labels",type=Path,help="Private CSV of physically verified labels: model,mac")
    parser.add_argument("--network-only",action="store_true",help="Skip Docker inspection")
    args = parser.parse_args()
    report,saved,records = {},{},[]
    if not args.network_only:
        try:
            report["server"],saved,records = host()
        except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError):
            report["server"]="Unverified: local Docker, server health, asset or database access unavailable"
    records.extend(read_records(args.leases,args.registry))
    if args.labels:
        with args.labels.open(encoding="utf-8-sig",newline="") as stream:
            for row in csv.DictReader(stream):
                model = row["model"].strip().lower()
                mac = mac_key(row["mac"])
                if model not in MODELS or not mac or (saved.get(model) and mac_key(saved[model])!=mac):
                    raise ValueError("Check conflicting labels")
                if any(mac_key(v)==mac for k,v in saved.items() if k!=model):
                    raise ValueError("Ambiguous hardware")
                saved[model]=mac
                records.append({"source":"label","mac":mac,"name":model if model!="coffee" else "smc01"})
    announcements,report["listeners"] = listen(8)
    records.extend(announcements)
    records.extend({"source":"arp","mac":row["mac"]} for row in read_arp_table()
                   if row.get("state") not in ("INCOMPLETE","FAILED") and mac_key(row.get("mac")))
    report["local_evidence"]=correlate(records,saved)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Inspection incomplete. Check local inputs: "+type(exc).__name__)
