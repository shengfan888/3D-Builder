"""Sim(3) only for camera rigs missing physical scale. All common projections are computed once before looking at held-out RGB-D."""
from evidence import *
import shutil
def centers(R,t):return -np.einsum('nji,nj->ni',R,t)
def setup(k,a,alt):
 version='alt' if alt else 'run1';key=k+'-'+a;f=r/version/key;f.mkdir(exist_ok=True,parents=True)
 if (f/'verify-seal.json').exists():return
 base=r/'run1'/key;meta=read(base/'report.json')
 seal=read(base/'build-seal.json')
 assert sha(base/'model.glb')==seal['outputs']['model.glb'] and seal['appcontainer']
 if alt:
  for name in ['model.glb','report.json','build-seal.json']:
   if not (f/name).exists():shutil.copyfile(base/name,f/name)
 target='R' if alt else 'B';ids=cfg[k]['fit']
 Rt,tt,kt=rig(k,target,ids);Y=centers(Rt,tt)
 R,t,_=rig(k,a,ids);X=centers(R,t);x=X-X.mean(0);y=Y-Y.mean(0)
 u,sigma,vt=np.linalg.svd(y.T@x);S=np.diag([1,1,np.linalg.det(u@vt)]);Q=u@S@vt
 scale=np.sum(sigma*S.diagonal())/np.sum(x*x) if a in 'AK' else 1.
 tr=Y.mean(0)-scale*Q@X.mean(0)
 center=scale*Q@np.array(meta['center'])+tr;axes=Q@meta['axes']
 factor=scale*meta['scale']*1000/meta['export_reference_mm']
 err=np.linalg.norm(x@Q.T*scale-y,axis=1)
 hold=cfg[k]['hold'];RH,tH,KH=rig(k,target,hold)
 cams=[]
 for j,P,T,m in zip(hold,RH,tH,KH):
  h=dict(frame=j,K=m.ravel().tolist(),R=(P@axes).tolist(),t=(P@center+T).tolist())
  if k in lf:h['dist']=D.tolist()
  cams.append(h)
 obj=dict(id=key,reference=target,mm_per_asset_m=float(factor),training_pose_median_mm=float(np.median(err)),transform=dict(scale=scale,Q=Q.tolist(),t=tr.tolist()),cameras=cams)
 (f/'cameras.json').write_text(json.dumps(obj,indent=1),'utf8')
 print(version,key,round(factor,3),round(np.median(err),2),flush=True)
if __name__=='__main__':
 for k in cfg:
  for a in arms(k):
   setup(k,a,False)
   if k in lf:setup(k,a,True)
