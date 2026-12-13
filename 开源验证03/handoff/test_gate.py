"""Post-hoc replay of saved independent observations. Include missing/invalid records."""
from pathlib import Path
import hashlib,json,subprocess,sys,copy
H=Path(__file__).resolve().parent
D=H/sys.argv[1];assert D.parent.resolve()==H and not D.exists()
D.mkdir()
def write(p,obj):p.write_text(json.dumps(obj,indent=2),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
brief=D/'brief.json'
write(brief,{'target':'slot+signal/web187/24fps/v1','tests':{'ids':{'eq':True},'shape':{'eq':True},'timestamps':{'eq':25},'maxerr':{'min':0,'max':.001}}})
out=[]
def check(name,obs,file,expected):
 p=D/(name+'.json');write(p,obs)
 args=[sys.executable,'-B',str(H.parent/'skill/inspect-3d-handoff/scripts/check.py'),str(brief),str(p),str(file)]
 r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 x={'case':name,'candidate':file.name,'expected':expected,'exit':r.returncode,'actual':json.loads(r.stdout),'command':args}
 print(name,r.returncode,x['actual']['status'])
 out.append(x)
 assert x['exit']==expected
for lab in ['trial3','trial4','trial5']:
 runs=[json.loads(l) for l in (H/lab/'calls.jsonl').read_text('utf8').splitlines()]
 proc=next(r for r in runs if 'measure.mjs' in str(r['command']))
 for row in json.loads((H/lab/'browser.json').read_text('utf8'))['rows']:
  if row['name'] not in ['keep0','keep','keep24','default']:continue
  obs={'target':'slot+signal/web187/24fps/v1','brief_sha256':sha(brief),'artifact_sha256':row['sha'],'exit':proc['exit'],'finished':True,'read':{'shape':row['shape'],'ids':row['ids'],'maxerr':row['error'],'timestamps':len(row['max_x'])}}
  file=H/lab/(row['name']+'.glb')
  check(lab+'_'+row['name'],obs,file,int(lab=='trial3' or row['name'] in ['keep','default']))
  if lab=='trial4' and row['name']=='keep0':ok=obs;src=file
for k,v in [('finished',False),('exit',17),('target','different'),('brief_sha256','stale'),('read',{}),('artifact_sha256','mismatch')]:
 check('bad_'+k,{**ok,k:v},src,2)
for k,v in [('shape',1),('maxerr','0.0'),('maxerr',None),('timestamps',None)]:
 check('missing_'+k+type(v).__name__,{**ok,'read':{**ok['read'],k:v}},src,2)
check('stale_file',ok,src.parent/'keep.glb',2)
write(D/'results.json',out)
