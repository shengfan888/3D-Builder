"""One prespecified follow-up. Hold camera/mesh/color rules fixed, increase the depth-carving safety margin by exactly 2 mm.
Validate on 6 further unseen angles halfway between the original holdout headings for each scene."""
import json,shutil,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text('utf8'))
ids={'cat':6,'duck':9,'ape':1}
def select():
 from fetch import fetch
 todo=[]
 for k,id in ids.items():
  p=root/'source/test'/f'{id:06}';gt=read(p/'scene_gt.json');cal=read(p/'scene_camera.json');split=read(p/'split.json')
  used=split['fit']+split['hold'];seen=[];pool=[]
  for s,ts in gt.items():
   v=ts[0];R=np.array(v['cam_R_m2c']).reshape(3,3);t=np.array(v['cam_t_m2c'])
   C=-R.T@t;d=np.linalg.norm(C);u=C/d
   if int(s) in used:seen.append(u);continue
   ray=np.array(cal[s]['cam_K']).reshape(3,3)@t
   x,y,_=ray/ray[2]
   if 105<x<535 and 92<y<380:pool.append((int(s),d,*u))
  a=np.array(pool);v=a[:,2:];chosen=[]
  for ang in range(41,360,60):
   az,el=np.radians([ang,35])
   target=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
   err=np.degrees(np.arccos(np.clip(v@target,-1,1)))
   sep=np.degrees(np.arccos(np.clip((v@np.array(seen).T).max(1),-1,1)))
   pick=(err**2+5*np.maximum(0,13-sep)**2+(np.maximum(0,a[:,1]-670)/28)**1.7).argmin()
   chosen.append(int(a[pick,0]));seen.append(v[pick])
  assert len(set(chosen+used))==44
  print(k,chosen,flush=True)
  (p/'extra.json').write_text(json.dumps(chosen))
  todo.extend([f'test/{id:06}/{sub}/{i:06}'+('_000000' if sub=='mask_visib' else '')+'.png' for i in chosen for sub in ['rgb','depth','mask_visib']])
 fetch(todo,8)
def run():
 import dispatch as controller
 controller.check()
 src=root/'src';tmp=root/'s3'/'adapter';tmp.mkdir(parents=True,exist_ok=True)
 code=(src/'produce.py').read_text('utf8');assert code.count('1.45/scale')==1
 (tmp/'produce.py').write_bytes(code.replace('1.45/scale','3.45/scale').encode('utf8'))
 controller.here=tmp
 for k in ids:
  task=k+'-C';dest=root/'s3'/task
  if not (dest/'build-seal.json').exists():controller.call(task,'build','s3')
  assert read(dest/'build-seal.json')['input']['evidence.npz']==read(root/'r2'/task/'build-seal.json')['input']['evidence.npz']
 controller.here=src
 for k,id in ids.items():
  p=root/'source/test'/f'{id:06}';gt=read(p/'scene_gt.json');cal=read(p/'scene_camera.json');frames=read(p/'extra.json')
  for a,ver in [('B','s3base'),('C','s3base'),('C','s3')]:
   task=k+'-'+a;dest=root/ver/task;dest.mkdir(parents=True,exist_ok=True)
   if (dest/'verify-seal.json').exists():continue
   if ver=='s3base':
    for f in ['model.glb','report.json','build-seal.json']:
     if not (dest/f).exists():controller.cp(root/'r2'/task/f,dest/f)
   meta=read(root/'r2'/task/'cameras.json');model=read(dest/'report.json')
   assert np.allclose(model['center'],meta['center']) and np.allclose(model['axes'],meta['axes']) and meta['mm_per_asset_m']==1000
   meta['cameras']=[]
   for i in frames:
    v=gt[str(i)][0];P=np.array(v['cam_R_m2c']).reshape(3,3)
    t=(P@meta['center']+v['cam_t_m2c']).tolist()
    meta['cameras'].append(dict(frame=i,K=cal[str(i)]['cam_K'],R=(P@meta['axes']).tolist(),t=t,t0=t))
   (dest/'cameras.json').write_text(json.dumps(meta,indent=2))
   controller.call(task,'verify',ver)
if __name__=='__main__':
 if 'select' in sys.argv:select()
 if 'run' in sys.argv:run()
