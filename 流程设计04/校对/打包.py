"""仅打包本批设计与核验记录，对离线手册和归档文件逐项核对。"""
from pathlib import Path
import hashlib,json,zipfile
D=Path(__file__).resolve().parent.parent
W=D.parent
def digest(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((D/'校对'/n).read_text(encoding='utf-8-sig'))
a=load('阅读版检查.json')
assert a['sha256']==digest((D/'工作流程设计.html').read_bytes()) and a['sameBytes'] and a['offline']
assert {x['width'] for x in a['viewports']}=={1440,390,320,760}
for x in a['viewports']:
    assert not x['extraRequests'] and not x['errors'] and x['expanded']==20 and len(x['downloadMatches'])==2 and x['printCases']==4
stats=load('规则校对.json')
assert not stats['missing'] and stats['scenario_rows']==36 and stats['prior_checks']==12
styles=load('样式检查.json')
assert styles['errors']==styles['warnings']==0 and styles['coverage']['render']['checked']
files=sorted([p for p in D.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt' and p.suffix in ('.md','.py','.mjs','.json','.csv','.png','.html','.txt')])
assert all(q.resolve().is_relative_to(D) for q in files)
manifest=D/'SHA256SUMS.txt'
data={p.relative_to(D).as_posix():digest(p.read_bytes()) for p in files}
manifest.write_bytes(''.join(v+'  '+k+'\n' for k,v in data.items()).encode())
files.append(manifest)
archive=W/'流程设计04-交付包.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as bundle:
    for p in files:bundle.write(p,p.relative_to(W).as_posix())
with zipfile.ZipFile(archive,'r') as bundle:
    assert bundle.testzip() is None and len(bundle.namelist())==len(files)
    assert bundle.read(D.name+'/'+manifest.name)==manifest.read_bytes()
    for k,v in data.items():assert digest(bundle.read(D.name+'/'+k))==v
sha=digest(archive.read_bytes())
archive.with_suffix('.sha256').write_bytes((sha+'  '+archive.name+'\n').encode())
print(json.dumps(dict(archive=archive.name,entries=len(files),size=archive.stat().st_size,sha256=sha,checks=stats),ensure_ascii=False))
