"""Host-only updater for an existing Umbrel Smarter Reborn Compose server."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
from contextlib import closing
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
APP = Path('/home/umbrel/umbrel/app-data/smarter-reborn')
IMAGE = 'smarter-reborn:v0.5.1'
SOURCE = '690edf73f6884f611a1e414066f86c13ee8ecd6c41beb2fc5983e7be8d5bda56'
LABEL = 'com.docker.compose.'


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(*args, env=None, timeout=120):
    # Never print inspect/config output or interpolated credentials.
    result = subprocess.run(args, capture_output=True, text=True, env=env, timeout=timeout)
    require(result.returncode == 0, f'{args[0]} {args[1]} failed (exit {result.returncode})')
    return result.stdout.strip()


def digest():
    h = hashlib.sha256()
    for path in sorted((ROOT/'app').rglob('*')):
        if path.suffix in ('.py', '.css', '.html', '.js'):
            h.update(str(path.relative_to(ROOT)).encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def server():
    ids = run('docker','ps','-q','--filter','label='+LABEL+'project=smarter-reborn',
              '--filter','label='+LABEL+'service=server').split()
    require(len(ids) == 1, 'Expected exactly one running smarter-reborn/server Compose service')
    return json.loads(run('docker','inspect',ids[0]))[0]


def mount_key(mount):
    return (mount['Destination'], mount['Type'], mount.get('Source',''),
            mount.get('Name',''), mount['RW'], mount.get('Propagation',''))


def data_mount(container):
    mounts = [m for m in container['Mounts']
              if m['Destination'].rstrip('/') == '/data']
    require(len(mounts) == 1, 'Expected one /data mount. No new database will be created.')
    return mounts[0]


def storage(container, config):
    mounts = container['Mounts']
    data = [m for m in mounts if m['Destination'].rstrip('/') == '/data']
    print('Storage: %d mounts, %d at /data.' % (len(mounts), len(data)), flush=True)
    require(len(data)==1, 'Expected one /data mount. No new database will be created.')
    m = data[0]
    planned = [v for v in config['services']['server'].get('volumes',[])
               if v['target'].rstrip('/')=='/data']
    require(len(planned)==1 and not planned[0].get('read_only'), 'Compose lacks a writable /data mount.')
    mount = planned[0]
    require(mount['type']==m['Type'], 'Compose would change the type of database storage.')
    print('Database storage type:',m['Type'],'writable:',m['RW'],flush=True)
    require(m['RW'], 'Database mount is read-only.')
    for other in mounts:
        if other is m:
            continue
        target = other['Destination'].rstrip('/')
        require(target and not target.startswith('/data/'), 'Nested mount may hide database files.')
        require(target != '/app' and not target.startswith('/app/app') and target != '/app/docs',
                'Another mount may override the updated application files.')
        require(not other['RW'] or other['Type']=='tmpfs',
                'Additional writable storage needs separate backup review.')
    source = Path(m.get('Source',''))
    require(source.is_absolute() and source.is_dir(), 'Docker data source is unavailable on this host.')
    source = source.resolve(strict=True)
    app = APP.resolve(strict=True)
    require(source not in app.parents, 'Refusing a data mount containing the app or its backup directory.')
    if m['Type']=='volume':
        name = m.get('Name','')
        require(config['volumes'][mount['source']]['name']==name, 'Compose would change the database volume.')
        require(name.startswith('smarter-reborn_'), 'Unrecognised volume ownership; refusing to modify it.')
        volume = json.loads(run('docker','volume','inspect',name))[0]
        require(volume['Driver']=='local' and not volume.get('Options')
                and (volume.get('Labels') or {}).get(LABEL+'project')=='smarter-reborn'
                and Path(volume['Mountpoint']).samefile(source), 'Cannot verify local Compose volume ownership.')
    else:
        require(m['Type']=='bind', 'Unsupported database mount type.')
        planned_path = Path(mount.get('source',''))
        require(planned_path.is_absolute() and planned_path.is_dir() and planned_path.samefile(source),
                'Installed Compose and running Docker disagree on /data. No storage changes made.')
        # A bind alias can share an inode without sharing the same path. Compare
        # the database too, and archive the resolved directory if outside APP.
        require(source == app or app in source.parents or
                any(part in ('smarter-reborn','smarter-reborn-data') for part in source.parts),
                'External bind directory is not clearly dedicated to Smarter Reborn. Review mount ownership.')
        print('Docker and Compose agree on /data.',flush=True)
    db = source/'smarter-reborn.db'
    require(db.is_file() and not db.is_symlink(), 'Database file missing or symlinked in Docker storage.')
    if m['Type']=='bind':
        planned_db = planned_path/db.name
        require(planned_db.is_file() and not planned_db.is_symlink() and planned_db.samefile(db),
                'Compose would not use the running SQLite file.')
    with db.open('rb') as f:
        require(f.read(16)==b'SQLite format 3\x00','Database file is empty or lacks a SQLite header.')
    probe = """import os
p='/data/smarter-reborn.db'
assert not os.path.islink(p)
s=os.stat(p)
print(s.st_dev,s.st_ino)
"""
    stat = db.stat()
    require(run('docker','exec',container['Id'],'python','-c',probe)==f'{stat.st_dev} {stat.st_ino}',
            'Container and backup source do not see the same SQLite file.')
    print('SQLite header and host/container file identity verified.',flush=True)
    external = source != app and app not in source.parents
    print('Backup scope:', 'application + separate data archive' if external else 'application including data',
          flush=True)
    return source if external else None, (stat.st_dev, stat.st_ino)


SMOKE = """
import pathlib,hashlib,sys
h=hashlib.sha256()
for p in sorted(pathlib.Path('app').rglob('*')):
    if p.suffix in ('.py','.css','.html','.js'):
        h.update(str(p).encode()+b'\\0'+hashlib.sha256(p.read_bytes()).digest())
assert h.hexdigest()==sys.argv[1]
sys.path.insert(0,'app/backend')
import main
assert main.VERSION=='0.5.1'
assert main.APP.conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
"""

HEALTH = """
import urllib.request,json,pathlib,os
def get(path):
    return urllib.request.urlopen('http://127.0.0.1:'+os.environ['SMARTER_PORT']+path,timeout=3).read()
assert json.loads(get('/api/health'))['ok']
status=json.loads(get('/api/status'))
assert status['version']=='0.5.1'
assert status['build_id']==os.environ['SMARTER_BUILD_ID']
assert isinstance(json.loads(get('/api/devices'))['devices'],list)
for path in ('/api/adapters','/api/settings','/api/scan','/api/scan/subnet',
             '/api/kitchen','/api/blinkup/info'):
    assert isinstance(json.loads(get(path)),dict)
index=get('/')
assert b'id="tiles"' in index
assert b'id="build-id"' in index
for file in ('index.html','kitchen.js','snapshot.js','kitchen.css','advanced.html','app.js','styles.css'):
    assert get('/' if file=='index.html' else '/'+file)==(pathlib.Path('/app/app/frontend')/file).read_bytes()
"""


def verified_backup(directory, archive, identity):
    with tarfile.open(archive,'x',dereference=False) as output:
        output.add(directory,arcname='.')
    contains_db = False
    with tarfile.open(archive,'r:') as saved:
        for item in saved:
            if not (item.isfile() or item.islnk()):
                continue
            path = directory/item.name
            with path.open('rb') as live, saved.extractfile(item) as copy:
                stat = os.fstat(live.fileno())
                if (stat.st_dev, stat.st_ino)==identity:
                    contains_db = True
                while True:
                    block = live.read(1024*1024)
                    require(block==copy.read(1024*1024),'Backup content comparison failed.')
                    if not block:
                        break
    return contains_db


def snapshot_database(source, target):
    require(source.is_file() and not source.is_symlink(), 'Missing or linked database.')
    require(not target.exists(), 'Backup destination already exists.')
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as live:
        with closing(sqlite3.connect(target)) as saved:
            live.backup(saved)
            require(saved.execute('PRAGMA integrity_check').fetchall()==[('ok',)],
                    'Database snapshot failed integrity check.')


