"""Evaluation-only. One fixed similarity fitted to the TRAINING camera centres for A and K. No held pixels or depth used to align."""
from pathlib import Path
import numpy as np,json,sys
root=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text('utf8'))
def rig(k,a):
 e=np.load(root/'evidence'/k/(a+'.npz'))
 r=e['R']
 return r,-np.einsum('nji,nj->ni',r,e['t'])
def run(version):
 for id,k in [(1,'ape'),(6,'cat'),(9,'duck')]:
  d=root/'source'/'test'/f'{id:06}'
  gt,cal,split=(read(d/f) for f in ['scene_gt.json','scene_camera.json','split.json'])
  r,Y=rig(k,'B')
  ref=np.array(read(root/version/(k+'-B')/'report.json')['center'])
  for a in 'AKBC':
   path=root/version/(k+'-'+a)
   model=read(path/'report.json')
   if a in 'AK':
    R,X=rig(k,a);x=X-X.mean(0);y=Y-Y.mean(0)
    u,s,vt=np.linalg.svd(y.T@x);Q=u@vt
    assert np.linalg.det(Q)>.999
    scale=s.sum()/np.sum(x*x);tr=Y.mean(0)-Q@X.mean(0)*scale
    err=np.linalg.norm(x@Q.T*scale-y,axis=1)
    angles=np.degrees(np.arccos(np.clip(((R@Q.T*r).sum((1,2))-1)/2,-1,1)))
   else:Q=np.eye(3);tr=np.zeros(3);scale=1.;err=angles=np.zeros(32)
   center=scale*Q@np.array(model['center'])+tr
   axes=Q@model['axes']
   factor=scale*model['scale']*1000/model['export_reference_mm']
   cams=[]
   for i in split['hold']:
    t=gt[str(i)][0]
    P=np.array(t['cam_R_m2c']).reshape(3,3)
    cams.append(dict(frame=i,K=cal[str(i)]['cam_K'],R=(P@axes).tolist(),t=(P@center+t['cam_t_m2c']).tolist(),t0=(P@ref+t['cam_t_m2c']).tolist()))
   out=dict(id=k+'-'+a,mm_per_asset_m=factor,center=center.tolist(),axes=axes.tolist(),training_pose_median_mm=float(np.median(err)),training_rotation_median_deg=float(np.median(angles)),train_alignment=dict(scale=scale,R=Q.tolist(),t=tr.tolist()),train_center_delta=(center-ref).tolist(),cameras=cams)
   (path/'cameras.json').write_text(json.dumps(out,indent=2))
   print(k,a,'size factor',round(factor,2),'camera error',round(np.median(err),3),'rotation',round(np.median(angles),3),'ctr diff',(center-ref).round(2))
if __name__=='__main__':run(sys.argv[1])
