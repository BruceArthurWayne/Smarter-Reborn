"""Host-side deployment for one known Umbrel installation. Never log raw inspect output."""
import contextlib
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import select
import shutil
import signal
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse

ROOT = Path(__file__).resolve().parent
base = runpy.run_path(str(ROOT/'scripts/update-existing.py'))
run, require, server = (base[k] for k in ('run','require','server'))
APP = base['APP']
DATA = APP/'data/UNCONFIGURED'
DB = DATA/'smarter-reborn.db'
FILES = [APP/'docker-compose.yml',APP/'docker-compose.umbreld.yml']
COMMON = Path('/opt/umbreld/source/modules/apps/legacy-compat/docker-compose.common.yml')
TAG = 'smarter-reborn:v0.4.1'
NAME = 'smarter-reborn_server_1'
LABEL = 'com.docker.compose.'
IDENTITY = None  # Set only in a private, host-verified build.


def say(message):
    print(message,flush=True)


def env_of(container):
    return dict(pair.split('=',1) for pair in container['Config'].get('Env') or [])


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def same_db():
    st = DB.stat()
    require(not DB.is_symlink() and (st.st_dev,st.st_ino)==IDENTITY,
            'Database identity changed. No replacement database will be created.')


def records(path):
    """Compare settings and inventory privately without printing values."""
    with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Database integrity check failed.')
        return tuple(db.execute('SELECT * FROM '+table+' ORDER BY rowid').fetchall()
                     for table in ('devices','settings'))


def target(values):
    require(values.get('APP_HOST')==NAME and str(values.get('APP_PORT'))=='8080',
            'Gateway target does not match the private server on 8080.')
    require(values.get('APP_PROTOCOL','http')=='http' and
            str(values.get('PROXY_AUTH_ADD','true')).lower()=='true' and
            not values.get('PROXY_AUTH_WHITELIST') and not values.get('PROXY_AUTH_BLACKLIST'),
            'Nonstandard gateway authentication or protocol needs review.')


def auth_probe(path):
    conn = http.client.HTTPConnection('127.0.0.1',8371,timeout=5)
    try:
        conn.request('GET',path)
        response = conn.getresponse()
        location = urllib.parse.urlsplit(response.getheader('Location',''))
        query = urllib.parse.parse_qs(location.query)
        require(response.status in (301,302,303,307,308) and
                location.path.rstrip('/')=='/app-auth' and query.get('app')==['smarter-reborn'],
                'Port 8371 did not present the expected Smarter Reborn authentication redirect.')
    finally:
        conn.close()


def route():
    manifest = (APP/'umbrel-app.yml').read_text()
    require(re.search(r'''(?m)^port:\s*["']?8371["']?\s*(?:#.*)?$''',manifest),
            'Manifest does not identify port 8371.')
    custom = APP/'.env.app_proxy'
    if custom.exists():
        require(not any(line.strip() and not line.lstrip().startswith('#') for line in custom.read_text().splitlines()),
                'Custom proxy overrides need review; refusing ambiguous routing.')
    proxies = []
    for cid in run('docker','ps','-q').split():
        item = json.loads(run('docker','inspect',cid))[0]
        env = env_of(item)
        publishes = any(b.get('HostPort')=='8371' for group in
                        (item['NetworkSettings'].get('Ports') or {}).values() for b in group or [])
        if publishes or env.get('APP_HOST')==NAME:
            target(env)
            require(publishes,'Sidecar ownership of 8371 could not be proven.')
            proxies.append(item['Id'])
    require(len(proxies)<=1,'Multiple gateway candidates.')
    rendered = APP/'app-gateway.json'
    if rendered.exists():
        target(json.loads(rendered.read_text()))
    if proxies:
        mode = 'Docker sidecar'
    else:
        require(rendered.is_file(), 'No Docker proxy or rendered app-gateway.json; route unconfirmed.')
        listeners = run('ss','-H','-ltnp','sport = :8371')
        pids = set(re.findall(r'pid=(\d+)',listeners))
        require(len(pids)==1,'Cannot isolate a single gateway listener on 8371.')
        proc = Path('/proc',next(iter(pids)))
        require(b'umbreld' in (proc/'cmdline').read_bytes() or
                'umbreld.service' in (proc/'cgroup').read_text() or
                (proc/'cwd').resolve()==Path('/opt/umbreld'),
                'Could not establish that umbreld owns the 8371 listener.')
        mode = 'native umbreld gateway'
    auth_probe('/')
    auth_probe('/api/health')
    say(f'Route verified: 8371 → {mode} (authentication required) → private server:8080.')
    return mode


def image_patch(text, new):
    """Refuse ambiguous YAML. Also compare the normalized Compose models below."""
    pattern = r'''(?m)^([ \t]+image:[ \t]*)(["']?)smarter-reborn:v0\.4\.1\2([ \t]*(?:#.*)?)$'''
    out, count = re.subn(pattern,lambda m:m[1]+m[2]+new+m[2]+m[3],text)
    require(count==1,'Expected exactly one literal v0.4.1 image in each app Compose file.')
    return out


def command(state,*args, file=None, fragment=None, timeout=120):
    env = dict(os.environ,**state['environment'])
    return run('docker','compose','--project-directory',state['wd'],'-p','smarter-reborn',
               '-f',str(fragment or COMMON),'-f',str(file or FILES[1]),*args,env=env,timeout=timeout)


def model(state,file=None,fragment=None):
    return json.loads(command(state,'config','--format','json',file=file,fragment=fragment))


def check_models(state, stage):
    cfg = model(state)
    require(set(cfg['services'])=={'server'},'Runtime Compose service list changed.')
    service = cfg['services']['server']
    require(service.get('image')==TAG and not service.get('ports') and
            service.get('network_mode')!='host' and service.get('pull_policy') not in ('always','build'),
            'Unexpected image, publication or pull policy.')
    for index, original in enumerate(FILES):
        require(original.is_file() and not original.is_symlink() and original.stat().st_nlink==1,
                'Compose source must be a regular file.')
        fragment = COMMON if index else COMMON.with_name('docker-compose.app_gateway.yml')
        if not fragment.exists():
            fragment = stage/'gateway.yml'
            fragment.write_text('services:\n  app_proxy:\n    image: placeholder\n')
        before = model(state,original,fragment)
        if index==0:
            target(before['services']['app_proxy']['environment'])
            source = before['services']['server']
            require(source.get('image')==TAG and not source.get('ports') and
                    source.get('environment',{}).get('SMARTER_PORT')=='8080' and
                    any(m.get('source')==str(DATA) and m.get('target')=='/data'
                        for m in source.get('volumes',[])), 'Persistent Compose source differs from runtime.')
        newfile = stage/original.name
        newfile.write_text(image_patch(original.read_text(),state['tag']))
        before['services']['server']['image'] = state['tag']
        require(model(state,newfile,fragment)==before,'Staged Compose would change more than the image.')
    return cfg


def preflight(stage):
    require(os.geteuid()==0 and sys.stdin.isatty(),'Interactive root terminal required.')
    require(not os.getenv('DOCKER_HOST') and run('docker','context','show')=='default','Local Docker required.')
    require(shutil.which('systemd-run') and Path('/run/systemd/system').is_dir(),'Rollback timer unavailable.')
    require(base['digest']()==base['SOURCE'],'Release file hash mismatch.')
    c = server()
    labels = c['Config']['Labels']
    env = env_of(c)
    require(c['Name']=='/'+NAME and c['Config']['Image']==TAG and c['State']['Running'] and
            not c['HostConfig'].get('PortBindings') and c['HostConfig']['NetworkMode']!='host',
            'Live server image, name or isolation differs from expected.')
    require(run('docker','image','inspect','-f','{{.Id}}',TAG)==c['Image'],'Old tag differs from running image.')
    require(env.get('SMARTER_DB')=='/data/smarter-reborn.db' and env.get('SMARTER_PORT')=='8080' and
            env.get('SMARTER_POLL_SECONDS','30')=='30','Unexpected backend settings.')
    require(labels[LABEL+'project.config_files'].split(',')==[str(COMMON),str(FILES[1])],
            'Unexpected Compose layers. No changes made.')
    require(base['data_mount'](c)['Source']==str(DATA) and DATA.resolve().is_relative_to(APP.resolve()),
            'Unexpected persistent data directory.')
    require(not any(m['Destination'].startswith('/app') for m in c['Mounts']),
            'Unexpected application path mount; image could be shadowed.')
    same_db()
    try:
        report,_,_ = runpy.run_path(str(ROOT/'scripts/inspect_host.py'))['host'](include_logs=False)
    except Exception as exc:
        raise RuntimeError("Cannot verify the private backend socket, HTTP identity and source hashes.") from exc
    say('Previous backend version: '+report['version']+' · verified listener: '+str(report['listener']))
    say('Exact source matches: '+(', '.join(report['matching_source_trees']) or 'unrecognised'))
    for name,result in report['assets'].items():
        if isinstance(result,dict):
            say(name+' matches: '+(', '.join(result['matching_sources']) or 'unrecognised'))
    require(report['configured']==report['listener']==8080 and report['version']=='0.4.1',
            'Live listener/version differs from the approved upgrade path.')
    require(all(isinstance(report['assets'][name],dict) and report['assets'][name]['served_matches_disk']
                for name in ('index.html','app.js','styles.css')),
            'Active dashboard files differ from the previous image filesystem.')
    mode = route()
    release = '0.5.1-'+secrets.token_hex(5)
    state = dict(tag='smarter-reborn:v'+release,release=release,old=c['Image'],container=c['Id'],
                 wd=labels[LABEL+'project.working_dir'],mode=mode,
                 environment={k:v for k,v in env.items() if k.startswith('SMARTER_')})
    state['environment'].update(APP_ID='smarter-reborn',APP_DATA_DIR=str(APP),
                                APP_PROXY_PORT='8371',UMBREL_ROOT=str(APP.parents[1]))
    failure = 'Cannot reproduce the installed Compose configuration.'
    for directory in (APP,DATA.parent):
        state['environment']['APP_DATA_DIR'] = str(directory)
        if command(state,'config','--hash','server').split()[-1]==labels[LABEL+'config-hash']:
            break
    else:
        raise RuntimeError(failure)
    cfg = check_models(state,stage)
    configured = cfg['services']['server'].get('environment',{})
    require(all(env.get(k)==str(v) for k,v in configured.items()) and
            not {'SMARTER_BUILD_ID','SMARTER_REVIEW_MARKER'}.intersection(configured),failure)
    base['storage'](c,cfg)
    require(not any(x.is_symlink() and not x.resolve().is_relative_to(APP.resolve()) for x in APP.rglob('*')),
            'App references external files outside the backup scope.')
    size = sum(x.stat().st_size for x in APP.rglob('*') if x.is_file())
    image_size = int(run('docker','image','inspect','-f','{{.Size}}',TAG))
    require(shutil.disk_usage(APP.parent.parent).free>size*3+image_size*2+600_000_000,
            'Insufficient backup space.')
    state['original'] = [digest(f) for f in FILES]
    state['updated'] = [digest(stage/f.name) for f in FILES]
    state['common'] = digest(COMMON)
    state['mounts'] = sorted([list(base['mount_key'](m)) for m in c['Mounts']])
    return state


def backup(state, folder):
    for f in FILES+[COMMON]:
        shutil.copy2(f,folder/f.name)
    image = folder/'original-image.tar'
    run('docker','image','save','-o',str(image),TAG,timeout=900)
    with tarfile.open(image) as archive:
        entry = json.load(archive.extractfile('manifest.json'))[0]
        require('sha256:'+hashlib.sha256(archive.extractfile(entry['Config']).read()).hexdigest()==state['old'],
                'Saved image ID mismatch.')
        layers = json.loads(archive.extractfile(entry['Config']).read())['rootfs']['diff_ids']
        require(len(layers)==len(entry['Layers']),'Backup layer count mismatch.')
        for name,expected in zip(entry['Layers'],layers):
            import gzip
            stream = archive.extractfile(name)
            if stream.peek(2)[:2]==b'\x1f\x8b':
                stream = gzip.GzipFile(fileobj=stream)
            h = hashlib.sha256()
            for block in iter(lambda:stream.read(1024*1024),b''):
                h.update(block)
            require('sha256:'+h.hexdigest()==expected,'Backup layer failed verification.')
    base['snapshot_database'](DB,folder/'online.db')
    say('Verified original image layers and online database snapshot.')


def atomic_copy(source,dest):
    fd,temp = tempfile.mkstemp(dir=dest.parent,prefix='.sr-')
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(source.read_bytes())
            stream.flush()
            st = dest.stat()
            os.fchown(fd,st.st_uid,st.st_gid)
            os.fchmod(fd,st.st_mode & 0o777)
            os.fsync(fd)
        os.replace(temp,dest)
        directory = os.open(dest.parent,os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temp).unlink(missing_ok=True)


def recreate(state):
    command(state,'up','-d','--no-deps','--force-recreate','--no-build','--pull','never','server',timeout=150)


def verify(state,candidate):
    expected = state['image'] if candidate else state['old']
    for _ in range(40):
        c = server()
        require(c['Image']==expected and c['Name']=='/'+NAME and
                not c['HostConfig'].get('PortBindings') and c['HostConfig']['NetworkMode']!='host',
                'Running image or network isolation mismatch.')
        same_db()
        require(base['data_mount'](c)['Source']==str(DATA) and
                sorted([list(base['mount_key'](m)) for m in c['Mounts']])==state['mounts'],
                'Unexpected active mount.')
        if c['State'].get('Health',{}).get('Status','healthy' if not candidate else '')=='healthy':
            break
        time.sleep(1)
    else:
        raise RuntimeError('Container did not become healthy.')
    env = env_of(c)
    require(env.get('SMARTER_PORT')=='8080','Backend port changed.')
    base['storage'](c,model(state))
    if candidate:
        require(env.get('SMARTER_BUILD_ID')==state['release'] and
                env.get('SMARTER_REVIEW_MARKER')==str('/data/.approved-'+state['release']),
                'Deployment identifier mismatch.')
        run('docker','exec','-w','/app',c['Id'],'python','-B','-c',HASH_CHECK,base['SOURCE'])
        run('docker','exec',c['Id'],'python','-B','-c',base['HEALTH']+LIVE_CHECK,timeout=30)
    else:
        run('docker','exec',c['Id'],'python','-c',
            "import urllib.request,json;assert json.load(urllib.request.urlopen('http://127.0.0.1:8080/api/health',timeout=5))['ok']")
    require(route()==state['mode'],'Gateway implementation changed.')


HASH_CHECK = base['SMOKE'].split('sys.path.insert')[0]
LIVE_CHECK = """
import re
sections = re.findall(rb'<section[^>]* id="([^"]+)"',index)
assert len(set(sections))==13
assert all(b'href="#'+section+b'"' in index for section in sections)
for path in ('/api/kitchen','/api/blinkup/events'):
    assert isinstance(json.loads(get(path)),dict)
assert len(json.loads(get('/api/kitchen'))['devices'])==3
for data in [dict(model='ikettle',target=80,warm=0),dict(model='coffee',cups=2,strength='Medium',source='Beans',warm=0),dict(model='fridgecam')]:
    req=urllib.request.Request('http://127.0.0.1:8080/api/simulate',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    assert json.load(urllib.request.urlopen(req,timeout=3))['state']=='Simulation mode'
"""


def restore(folder):
    state = json.loads((folder/'state.json').read_text())
    if (folder/'committed').exists() or (folder/'restored').exists():
        return
    say('Restoring previous application…')
    same_db()
    for i,f in enumerate(FILES):
        require(digest(f) in (state['original'][i],state['updated'][i]),'Unexpected concurrent Compose edit.')
        if digest(f)!=state['original'][i]:
            require(digest(folder/f.name)==state['original'][i],'Backup configuration checksum mismatch.')
            atomic_copy(folder/f.name,f)
    require(run('docker','image','inspect','-f','{{.Id}}',TAG)==state['old'],'Old image tag changed.')
    if run('docker','ps','-aq','--no-trunc','--filter','name=^/'+NAME+'$')==state['container']:
        run('docker','start',state['container'])
    else:
        recreate(state)
    verify(state,False)
    (folder/'restored').touch()
    say('Previous image, database mount, backend health and authentication route verified.')


def confirm(state):
    say('Open the existing Smarter Reborn icon in Umbrel and sign in normally.')
    say('Check the dashboard and simulations. In System health, enter the Build value below.')
    say('You have 5 minutes. Empty input, mismatch or timeout rolls back. Never enter a password here.')
    ready,_,_ = select.select([sys.stdin],[],[],300)
    require(ready and sys.stdin.readline().strip()==state['release'],'Live dashboard confirmation missing.')


def deploy():
    stage = ROOT/'proposed'
    stage.mkdir()
    state = preflight(stage)
    folder = Path(tempfile.mkdtemp(prefix='sr-recovery-',dir=APP.parent.parent))
    say('Private recovery directory: '+str(folder))
    shutil.copytree(ROOT,folder/'release')
    backup(state,folder)
    say('Building unique private release and testing without network access…')
    run('docker','build','-f',str(ROOT/'umbrel-app/Dockerfile'),'--build-arg','RELEASE='+state['release'],
        '--build-arg','REVIEW_MARKER=/data/.approved-'+state['release'],
        '-t',state['tag'],str(ROOT),timeout=1200)
    state['image'] = run('docker','image','inspect','-f','{{.Id}}',state['tag'])
    run('docker','run','--rm','--network','none','--no-healthcheck','-e','SMARTER_DB=/tmp/test.db',
        '-e','SMARTER_REVIEW_MARKER=',state['tag'],'python','-B','-c',base['SMOKE'],base['SOURCE'])
    require(server()['Id']==state['container'] and route()==state['mode'] and digest(COMMON)==state['common']
            and [digest(f) for f in FILES]==state['original'],'Deployment inputs changed during build.')
    same_db()
    (folder/'state.json').write_text(json.dumps(state))
    unit = 'sr-revert-'+state['release'].split('-')[-1]
    run('systemd-run','--unit='+unit,'--on-active=20m','--timer-property=AccuracySec=1s',
        '/usr/bin/python3','-I','-B',str(folder/'release/release.py'),'--recover')
    run('systemctl','is-active',unit+'.timer')
    try:
        run('docker','stop','-t','60',state['container'])
        same_db()
        require(base['verified_backup'](APP,folder/'application.tar',IDENTITY),'Database missing from stopped archive.')
        base['snapshot_database'](DB,folder/'stopped.db')
        saved_records = records(folder/'stopped.db')
        require(records(DB)==saved_records,'Saved settings or devices differ from the stopped database.')
        require([digest(f) for f in FILES]==state['original'],'Compose changed during backup.')
        checksums = {p.name:digest(p) for p in folder.iterdir() if p.is_file()}
        (folder/'SHA256SUMS').write_text(''.join(h+'  '+name+'\n' for name,h in checksums.items()))
        run('docker','run','--rm','--network','none','--no-healthcheck','-v',str(folder/'stopped.db')+':/saved.db:ro',
            '-e','SMARTER_DB=/tmp/rehearsal.db','-e','SMARTER_REVIEW_MARKER=',state['tag'],
            'python','-B','-c',"import shutil;shutil.copyfile('/saved.db','/tmp/rehearsal.db')\n"+base['SMOKE'],base['SOURCE'])
        say('Stopped archive compared with source. Database restore rehearsal passed.')
        for f in FILES:
            atomic_copy(stage/f.name,f)
        require([digest(f) for f in FILES]==state['updated'],'Persistent Compose verification failed.')
        recreate(state)
        verify(state,True)
        say('Container health, file hashes, API, simulations and authentication challenge passed.')
        confirm(state)
        verify(state,True)
        require(records(DB)==saved_records,'Settings or device inventory changed during review.')
        require([digest(f) for f in FILES]==state['updated'],'Unexpected persistent configuration change.')
        marker = DATA/('.approved-'+state['release'])
        marker.touch(exist_ok=False)
        (folder/'committed').touch()
        say('Live dashboard confirmed. Deployment committed: '+state['tag'])
    except BaseException:
        for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGINT):
            signal.signal(sig,signal.SIG_IGN)
        restore(folder)
        raise
    finally:
        if (folder/'committed').exists() or (folder/'restored').exists():
            subprocess.run(['systemctl','stop',unit+'.timer'],capture_output=True)


def interrupt(*_):
    raise RuntimeError('Deployment interrupted.')


if __name__=='__main__':
    os.umask(0o077)
    try:
        with contextlib.ExitStack() as stack:
            lock = os.open(APP,os.O_DIRECTORY)
            stack.callback(os.close,lock)
            fcntl.flock(lock,fcntl.LOCK_EX if sys.argv[1:]==['--recover'] else fcntl.LOCK_EX|fcntl.LOCK_NB)
            if sys.argv[1:]==['--recover']:
                restore(ROOT.parent)
            elif sys.argv[1:]==['--apply']:
                for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGINT):
                    signal.signal(sig,interrupt)
                deploy()
            else:
                sys.exit("No action. Deployment requires separate approval.")
    except BaseException as error:
        sys.exit('Stopped: '+(str(error) if isinstance(error,RuntimeError) else type(error).__name__))
