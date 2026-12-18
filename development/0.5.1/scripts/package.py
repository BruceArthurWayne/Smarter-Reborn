"""Package only reviewed files. No workspace archives, caches or data directories."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import zipfile

root=Path(__file__).resolve().parents[1]
os.chdir(root)
raise SystemExit('Packaging host-specific deployment archives is disabled in this source export.')
os.umask(0o077)
out=root.parent/'smarter-reborn-0.5.1'
out.mkdir(exist_ok=True,mode=0o700)
helpers=runpy.run_path('scripts/update-existing.py')
if helpers['digest']()!=helpers['SOURCE'] or helpers['SOURCE']!=json.loads(
        Path('scripts/asset-hashes.json').read_text())['0.5.1 evidence']['tree']:
    raise RuntimeError("Source and tested hashes differ")


def collect(folder,allowed):
    return {str(p):p for p in Path(folder).rglob('*') if p.is_file() and
            (p.suffix in allowed or p.name=='Dockerfile') and '__pycache__' not in p.parts}


def files(*names):
    return {s:Path(s) for s in names}


checksums=[]
def package(name,members):
    filename=out/name
    with zipfile.ZipFile(filename,'w',zipfile.ZIP_DEFLATED) as z:
        for target,p in sorted(members.items()):
            if p.is_symlink() or not p.resolve().is_relative_to(root):
                raise ValueError("Unsafe path")
            z.write(p,target)
    with zipfile.ZipFile(filename) as z:
        if z.testzip():raise ValueError("Corrupt archive")
    checksums.append(hashlib.sha256(filename.read_bytes()).hexdigest()+'  '+name)


runtime=collect('app',{'.py','.js','.css','.html'})
deploy={**runtime,**files('__main__.py','release.py','umbrel-app/Dockerfile','.dockerignore',
                         'scripts/update-existing.py','scripts/inspect_host.py','scripts/asset-hashes.json',
                         'DEPLOYMENT.md')}
inspect={name+'.py':Path('app/backend')/(name+'.py') for name in ('evidence','kitchen','discovery')}
inspect['__main__.py']=Path('scripts/inspect_host.py')
inspect['asset-hashes.json']=Path('scripts/asset-hashes.json')
ha={str(p.relative_to('ha')):p for p in collect('ha/custom_components',{'.py','.json'}).values()
    if p.name not in ('cloud.py','authentication.py','blinkup.py','camera.py','local.py')}
ha.update({name:Path('ha')/name for name in ('hacs.json','README.md','LICENSE')})
package('Smarter-Reborn-Inspect.pyz',inspect)
package('Smarter-Reborn-Deploy-0.5.1.pyz',deploy)
package('Smarter-Reborn-HA-0.5.1.zip',ha)
package('Smarter-Reborn-Source-0.5.1.zip',{
    **deploy,**collect('scripts',{'.py','.cjs','.json'}),**collect('umbrel-app',{'.yml'}),
    **collect('umbrel-store',{'.yml'}),**collect('ha/custom_components',{'.py','.json'}),
    **collect('ha/tests',{'.py'}),**files('ha/LICENSE','ha/README.md','ha/hacs.json'),
    **{p.name:p for p in Path('.').glob('*.md')}})
(out/'SHA256SUMS').write_text('\n'.join(checksums)+'\n')
print('Verified',len(checksums),'archives')
