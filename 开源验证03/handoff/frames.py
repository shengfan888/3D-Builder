"""Freeze source series separately, then compare independent browser values. Python 3.13."""
import json,hashlib,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
D=H/sys.argv[1];assert D.parent.resolve()==H and not D.exists()
D.mkdir()
def save(p,x):p.write_text(json.dumps(x,indent=1),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lab=H/'trial4'
expected=json.loads((lab/'recheck.json').read_text('utf8'))
target='mixed-v1/Three187/t0=frame1/fps24/Once'
assert expected['fps']==24 and len(expected['max_x'])==25
def key(i):return 't='+str(i)+'/24'
brief=D/'brief.json'
rules={key(i):{'min':x-.001,'max':x+.001} for i,x in enumerate(expected['max_x'])}
rules.update({'shape':{'eq':True},'ids':{'eq':True}})
save(brief,{'target':target,'tests':rules})
data=json.loads((lab/'browser.json').read_text('utf8'))
assert data['expected']==expected and str(data['env']['three'])=='187'
proc=next(x for x in map(json.loads,(lab/'calls.jsonl').read_text().splitlines()) if 'measure.mjs' in str(x['command']))
results=[]
for r in data['rows'][-5:]:
 src=lab/(r['name']+'.glb')
 assert r['sha']==sha(src)
 obs={key(i):v for i,v in enumerate(r['max_x'])}
 obs.update({'shape':r['shape'],'ids':r['ids']})
 e={'brief_sha256':sha(brief),'artifact_sha256':r['sha'],'target':target,'exit':proc['exit'],'finished':True,'read':obs}
 for skip in [False,True] if r['name']=='keep24' else [False]:
  if skip:del obs[key(3)]
  f=D/(r['name']+('_drop' if skip else '')+'.json');save(f,e)
  cmd=[sys.executable,'-B',str(H.parent/'skill/inspect-3d-handoff/scripts/check.py'),str(brief),str(f),str(src)]
  p=subprocess.run(cmd,stdout=subprocess.PIPE)
  rec={'evidence':f.name,'file':src.name,'bytes':src.stat().st_size,'command':cmd,**json.loads(p.stdout)}
  results.append(rec)
  print(f.name,p.returncode,rec['detail'])
  assert p.returncode==(2 if skip else int(r['name'] in ['keep','default']))
save(D/'results.json',results)
