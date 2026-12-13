"""Write only to a new .replay-UTC directory. Compare CSVs and GLBs with the recorded fixtures."""
from pathlib import Path
from datetime import datetime, timezone
import os, sys, subprocess, hashlib, json, csv
from importlib.metadata import distributions
root = Path(__file__).resolve().parent
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
replay = root/('.replay-'+stamp)
replay.mkdir()
env = os.environ.copy()
env.update(TEMP=str(replay),TMP=str(replay),PYTHONDONTWRITEBYTECODE='1',
           BLENDER_USER_CONFIG=str(replay/'cfg'),BLENDER_USER_SCRIPTS=str(replay/'scripts'))
blender = os.environ.get('BLENDER_BIN',str(root.parents[1]/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
path = [str(root/'.deps'),str(root.parents[1]/'geometry/.deps')]
versions = {}
for dist in distributions(path=path):
    versions.setdefault(dist.name.lower(),dist.version)
required = dict(line.split('==') for line in (root/'requirements.txt').read_text().splitlines() if line)
tested = {key:versions.get(key) for key in required}
report = dict(utc=stamp,python=sys.version.split()[0],versions=tested,version_match=required==tested,
              scripts=[],files={})
for script in ('morph.py','tangent.py','atlas.py','geometry_checks.py'):
    if script in ('morph.py','tangent.py'):
        cmd = [blender,'-b','--factory-startup','--disable-autoexec','-t','2',
               '--python-exit-code','1','-P',str(root/script),'--',str(replay)]
    else:
        cmd = [sys.executable,'-B','-S',str(root/script),str(replay)]
    with (replay/(script+'.log')).open('wb') as log:
        subprocess.run(cmd,env=env,cwd=replay,stdout=log,stderr=subprocess.STDOUT,check=True)
    report['scripts'].append(script)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
files = sorted({f.name for directory in (root/'out',replay)
                for f in directory.iterdir() if f.suffix in ('.glb','.csv')})
for name in files:
    old,new = root/'out'/name,replay/name
    a,b = digest(old),digest(new)
    info = dict(sha256=a,replay_sha256=b,equal=a==b)
    if new.exists() and name.endswith('.csv'):
        with new.open(encoding='utf-8',newline='') as fp:
            info['rows'] = len(list(csv.DictReader(fp)))
    report['files'][name] = info
report['identical'] = sum(r['equal'] for r in report['files'].values())
result = json.dumps(report,ensure_ascii=True,indent=2)
(replay/'repeat.json').write_text(result,encoding='utf-8')
print(result)
if len(files)!=19 or report['identical']!=len(files) or not report['version_match']:
    sys.exit(1)
