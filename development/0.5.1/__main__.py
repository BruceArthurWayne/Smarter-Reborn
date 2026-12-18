"""Run on the workstation. Use the existing SSH trust store and interactive sudo."""
import hashlib
from pathlib import Path
import re
import shlex
import subprocess
import sys

if __name__ == '__main__':
    sys.exit('Source export: host-specific deployment is disabled.')
if sys.argv[1:] != ['--apply']:
    sys.exit("Review copy only. No installation requested.")
source = Path(sys.argv[0]).read_bytes()
digest = hashlib.sha256(source).hexdigest()
host = input("Existing Umbrel SSH destination: ").strip()
if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]*", host):
    sys.exit("Use an SSH host alias or user@hostname.")
ssh = ["ssh", "-o", "StrictHostKeyChecking=yes", "-o", "ForwardAgent=no",
       "-o", "ClearAllForwardings=yes", "-o", "ServerAliveInterval=15"]
remote = subprocess.check_output(ssh + [host,
    'set -eu; umask 077; f=$(mktemp /tmp/sr-upload.XXXXXXXXXXXX); cat > "$f"; echo "$f"'],
    input=source).decode().strip()
if not re.fullmatch(r"/tmp/sr-upload\.[A-Za-z0-9]{12}", remote):
    sys.exit("Unexpected SSH upload response. No deployment started.")
bootstrap = """
import hashlib,io,os,subprocess,sys,tempfile,zipfile
os.umask(0o077)
with open(sys.argv[1],'rb') as f: data=f.read(4*1024*1024)
if hashlib.sha256(data).hexdigest()!=sys.argv[2]:sys.exit('Transfer failed integrity check')
with tempfile.TemporaryDirectory(prefix='sr-stage-',dir='/var/tmp') as stage:
    zipfile.ZipFile(io.BytesIO(data)).extractall(stage)
    sys.exit(subprocess.call(['/usr/bin/python3','-I','-B',stage+'/release.py','--apply'],cwd=stage))
"""
command = "trap 'rm -f -- "+remote+"' EXIT; sudo /usr/bin/python3 -I -c "+shlex.quote(bootstrap)+" "+remote+" "+digest
sys.exit(subprocess.call(ssh+["-tt",host,command]))
