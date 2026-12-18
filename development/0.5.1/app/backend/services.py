"""Fixed public endpoints; never send user data or follow redirects."""
import concurrent.futures
import datetime as dt
import http.client
import json
import socket
import ssl

HOSTS = {
    "smarter-am":"smarter.am", "www-am":"www.smarter.am",
    "appspot":"smarter-live.appspot.com", "electric-imp":"api.electricimp.com",
    "firebase":"smarter-live.firebaseio.com", "identity":"identitytoolkit.googleapis.com",
    "support":"support.smarter.am", "imp-status":"status.electricimp.com",
}


def summary(document):
    if not isinstance(document,dict) or not isinstance(document.get("components"),list):
        return "Unexpected status response"
    rows = [c for c in document["components"] if isinstance(c,dict) and c.get("name")=="Production Imp Servers"]
    states = {"operational","degraded_performance","partial_outage","major_outage","under_maintenance"}
    if len(rows)!=1 or rows[0].get("status") not in states:
        return "Production status unknown"
    page = document.get("page")
    when = dt.datetime.fromisoformat(page["updated_at"].replace("Z","+00:00"))
    if when.tzinfo is None or abs((dt.datetime.now(dt.timezone.utc)-when).total_seconds())>86400:
        return "Status report out of date; current state unknown"
    return "Production Imp Servers: "+rows[0]["status"].replace("_"," ")+" · report "+when.isoformat()


def check(key):
    host = HOSTS[key]
    conn = http.client.HTTPSConnection(host,timeout=4,context=ssl.create_default_context())
    try:
        conn.connect()
        if key!="imp-status":
            return "DNS and TLS verified · account and device untested"
        conn.request("GET","/api/v2/summary.json",headers={"Accept":"application/json"})
        response = conn.getresponse()
        if response.status!=200 or response.headers.get_content_type()!="application/json":
            return "Public status unavailable"
        return summary(json.loads(response.read(262144)))
    except socket.gaierror:
        return "DNS lookup failed"
    except ssl.SSLCertVerificationError:
        return "Certificate verification failed"
    except ssl.SSLError:
        return "TLS negotiation failed"
    except TimeoutError:
        return "Timed out"
    except (KeyError,TypeError,ValueError,AttributeError):
        return "Status data could not be verified"
    except (OSError,http.client.HTTPException):
        return "Connection unavailable"
    finally:
        conn.close()


def cloud_checks():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(HOSTS)) as pool:
        return dict(zip(HOSTS,pool.map(check,HOSTS)))
