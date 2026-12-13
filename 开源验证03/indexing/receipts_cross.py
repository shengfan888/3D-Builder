"""Inject a retry and incomplete files into a disposable folder on this filesystem."""
import json,sys,tempfile,hashlib,subprocess,os
from pathlib import Path
I=Path(__file__).resolve().parent;D=I.parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
artifact=D/'handoff/exit2/ok/piece.glb'
assert sha(artifact)==sha(D/'handoff/exit2/caught/piece.glb')
data={}
with tempfile.TemporaryDirectory(prefix='receipt-',dir=I) as path:
 p=Path(path)
 brief=p/'brief.json';staged=p/'pending.json';live=p/'received.json'
 def check(label,want):
  r=subprocess.run([sys.executable,'-B',str(D/'skill/inspect-3d-handoff/scripts/check.py'),str(brief),str(live),str(artifact)],stdout=subprocess.PIPE)
  data[label]=json.loads(r.stdout)
  assert r.returncode==want,(label,r.stdout)
 def freeze(attempt):
  target='same-scene/Chrome/attempt-'+str(attempt)
  brief.write_text(json.dumps({'target':target,'tests':{'ok':{'eq':True}}}))
  return json.dumps({'target':target,'exit':0,'finished':True,'brief_sha256':sha(brief),'artifact_sha256':sha(artifact),'read':{'ok':True}})
 one=freeze(1);live.write_text(one);check('old',0)
 two=freeze(2);check('old_against_new',2)
 staged.write_text(two[:35]);check('partial_not_committed',2)
 staged.write_text(two);os.replace(staged,live);check('committed',0)
 staged.write_text(one);os.replace(staged,live);check('delayed_old',2)
 live.write_text(two[:40]);check('partial',2)
 live.write_text(two.replace('"exit": 0','"exit": 17'));check('exit_nonzero',2)
out={k:r['status'] for k,r in data.items()};print(out)
(I/'receipts_cross.json').write_text(json.dumps(out,indent=1),'utf8')
