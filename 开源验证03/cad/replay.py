"""Recreate STEP and browser evidence. Fail on changes except the STEP header timestamp."""
from datetime import datetime, timezone
from pathlib import Path
import csv, hashlib, json, os, re, subprocess, sys
root = Path(__file__).resolve().parent
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
dest = root/('.replay-'+stamp)
dest.mkdir()
env = os.environ.copy()
env.update(TEMP=str(dest), TMP=str(dest), PYTHONDONTWRITEBYTECODE='1')
for label,program in [('write',[sys.executable,'-B','-S','write_step.py']),
                      ('read',[sys.executable,'-B','-S','read_step.py']),
                      ('browser',['node','check.mjs'])]:
    with (dest/(label+'.log')).open('wb') as log:
        subprocess.run(program+[str(dest)],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
def digest(s):
    return hashlib.sha256(s).hexdigest()
def norm(s):
    # Only the date in FILE_NAME, never identifiers or other STEP fields.
    return re.sub(rb"(?<=FILE_NAME\('Open CASCADE Shape Model',')\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?=')",b'TIME',s)
report = dict(utc=stamp,files={},checks={})
for file in sorted((root/'out').iterdir()):
    before,now = file.read_bytes(),(dest/file.name).read_bytes()
    ok = norm(before)==norm(now) if file.suffix=='.step' else before==now
    report['files'][file.name] = dict(sha256=digest(before),new_sha256=digest(now),
                                      equal=before==now,match_except_step_header_date=ok)
def rows(file):
    with (dest/file).open(encoding='utf-8',newline='') as fp:
        return list(csv.DictReader(fp))
n,b = rows('native.csv'),rows('browser.csv')
coarse = [r for r in b if r['lod']=='coarse']
report['checks'] = dict(native=len(n)==6 and sum(int(r['names']) for r in n)==3 and n[-1]['names']=='3',
    web=len(b)==18 and all(r['web_names']=='0' for r in b),
    color=all(int(r['color_ok'])==int(r['src']!='plain') for r in b),
    positions=len(coarse)==9 and sum(int(r['fixed_ok']) for r in coarse)==3 and all(r['remapped_ok']=='1' for r in b))
text = json.dumps(report,indent=2)
(dest/'repeat.json').write_text(text,encoding='utf-8')
print(text)
if (len(report['files'])!=7 or not all(report['checks'].values()) or
        not all(f['match_except_step_header_date'] for f in report['files'].values())):
    sys.exit(1)
