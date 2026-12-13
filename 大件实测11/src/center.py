"""Separate shape evaluation: same training-mask triangulated center for every arm.
Reference direction from the ordered turntable with calibrated lens for LF; BOP for the hand tool."""
from cameras import *
from copy import deepcopy
def center():
 for k in cfg:
  version='alt' if k in lf else 'run1'
  ref='R' if k in lf else 'B'
  source=read(r/version/f'{k}-{ref}'/'cameras.json')
  for a in (arms(k)+('PHJ' if k in lf else '')):
   key=k+'-'+a;p=r/'center'/key
   p.mkdir(exist_ok=True,parents=True)
   if (p/'verify-seal.json').exists():continue
   src=r/version/key
   for fname in ['model.glb','build-seal.json','report.json']:
    if not (p/fname).exists():shutil.copyfile(src/fname,p/fname)
   old=read(src/'cameras.json');aligned=deepcopy(old)
   for a0,b0 in zip(aligned['cameras'],source['cameras']):
    a0['shift_mm']=(np.array(b0['t'])-a0['t']).tolist()
    a0['t']=b0['t']
   print(key,round(np.linalg.norm(aligned['cameras'][0]['shift_mm']),4))
   (p/'cameras.json').write_text(json.dumps(aligned,indent=1))
if __name__=='__main__':center()
