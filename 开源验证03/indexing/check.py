"""Cross-check catalogue, local links, test findings and bundle contents. Run in the original workspace."""
import csv,json,zipfile,hashlib,re,os,subprocess,sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse,unquote
I=Path(__file__).resolve().parent;D=I.parent;P=D.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads((D/p).read_text('utf-8-sig'))
def read(p):return list(csv.DictReader((D/p).open(encoding='utf-8-sig')))
out=P/'开源验证03-研究资料包.zip'
assert (P/'vision/results/inputs.csv').is_file()
r=read('策略索引.csv');a=read('特征反查.csv')
ids={x['id'] for x in r}
assert len(ids)==len(r)==92 and len(a)==169
assert len(set(x['url'] for x in r))==85
for s in r:
 assert set(s['related'].split())<=ids
 assert set(s['refs'].split())<={f['特征'] for f in a}
 u=urlparse(s['url'])
 assert u.scheme=='https' and u.netloc
for f in a:
 expected=[x['id'] for x in r if f['特征'] in x['refs'].split()]
 assert (' '.join(expected) or '本批未挂接')==f['策略编号']
for ln in (D/'freeze-2.sha256').read_text().splitlines():
 digest,name=ln.split('  ')
 assert sha((D/name).read_bytes())==digest
assert Counter(x['evidence'] for x in r)=={'实跑':63,'源码':12,'文档':17}
assert load('handoff/trial4/browser.json')['rows']==load('handoff/trial5/browser.json')['rows']
assert load('handoff/var1/result.json')==load('handoff/var2/result.json')
assert load('handoff/fallback4/summary.json')==load('handoff/fallback5/summary.json')
s=load('handoff/upstream1/rows.json')
assert len(s)==30 and sum(x.get('gate') is True for x in s)==25
assert sum(x.get('gate') is True and not x['browser_task'] for x in s)==15
assert sum(x['exit']==17 and x['browser_task'] for x in s)==4
for x in s:assert sha(Path(x['command'][x['command'].index('--input')+1]).read_bytes())==x['sha']
g=load('handoff/gate1/results.json')
assert Counter(x['exit'] for x in g)=={0:4,1:8,2:11}
assert [x['status'] for x in load('handoff/frames1/results.json')]==['FAIL','FAIL','PASS','UNKNOWN','PASS','PASS']
for n,status in [('keep24',0),('keep24_drop',2)]:
 test=subprocess.run([sys.executable,'-B','skill/inspect-3d-handoff/scripts/check.py','handoff/frames1/brief.json','handoff/frames1/'+n+'.json','handoff/trial4/keep24.glb'],cwd=D,stdout=subprocess.PIPE)
 assert test.returncode==status
assert all(x['entries']==len(ids) and x['download'] and x['noOverflow'] and not x['errors'] for x in load('indexing/browser.json'))
skip={'.venv','.deps','.runtime','.npm','.mirror','__pycache__','node_modules','node-compile-cache','.git','.cache'}
files={}
for parent,children,names in os.walk(D):
 children[:]=[c for c in children if c not in skip and not c.startswith('.replay-')]
 for name in names:
  p=Path(parent)/name
  assert p.resolve().is_relative_to(D) and not p.is_symlink()
  if p.suffix.lower() in ('.blend1','.pyc','.db','.zip','.exe','.dll','.pyd'):continue
  files[p.relative_to(D).as_posix()]=p
files['indexing/checks.json']=I/'checks.json'
prior=[];local=0
for name,p in files.items():
 if p.suffix!='.md':continue
 for url in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8-sig')):
  if url.startswith(('https://','http://','#')):continue
  t=(p.parent/unquote(url.split('#')[0])).resolve()
  if not t.is_relative_to(D):
   assert t.is_relative_to(P) and t.exists()
   prior.append([name,url]);continue
  key=t.relative_to(D).as_posix()
  assert key in files or (t.is_dir() and any(f.startswith(key+'/') for f in files)),(name,key)
  local+=1
report={'files':len(files),'local_targets':local,'previous':prior,'urls_in_catalogue':85,'strategies':len(r),'features':len(a),'upstream_files_checked':len(s),'repeated_trials_equal':['trial4/5 motion','var1/2 variants','fallback4/5 summary'],'gate_inputs':len(g),'skill_known_and_missing_frame':'PASS, UNKNOWN','catalogue_hash':sha((D/'策略索引.csv').read_bytes())}
print(report)
(I/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
forbid={s['sha256'] for s in read(P/'vision/results/inputs.csv')}
tmp=out.with_suffix('.staging')
manifest={}
with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for name,p in sorted(files.items()):
  data=p.read_bytes()
  key=D.name+'/'+name
  assert sha(data) not in forbid
  manifest[key]=sha(data);z.writestr(key,data)
 z.writestr(D.name+'/SHA256SUMS.txt',''.join(v+'  '+k+'\n' for k,v in manifest.items()).encode('utf8'))
with zipfile.ZipFile(tmp) as z:
 assert not z.testzip()
 assert all(sha(z.read(name))==d for name,d in manifest.items())
 assert len(z.namelist())==len(files)+1
os.replace(tmp,out)
digest=sha(out.read_bytes());out.with_suffix('.sha256').write_text(digest+'  '+out.name+'\n','utf8')
print(out.name,out.stat().st_size,digest)
