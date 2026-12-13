"""Route actual observations to four independent, read-only production branches. No held-out files."""
import os,sys,hashlib,json,time
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,cv2 as cv
cv.setNumThreads(1)
root=Path(__file__).resolve().parents[1]
IDs={'ape':1,'cat':6,'duck':9}
def read(f):return json.loads(f.read_text(encoding='utf8'))
def load(f):return cv.imdecode(np.fromfile(f,np.uint8),cv.IMREAD_UNCHANGED)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def prep(k,arm):
 path=root/'fit'/k; source=root/'source/test'/f'{IDs[k]:06}'
 dest=root/'evidence'/k;dest.mkdir(exist_ok=True,parents=True)
 ids=read(source/'split.json')['fit']
 records={};samples=[]
 if arm in ['A','K']:
  mode='colmap'+('_cal' if arm=='K' else '')
  s=(read(path/mode/'solution.json')['models'][0]['views'] if os.environ.get('SFM_BASELINE')=='1' else read(path/('board-'+arm+'.json'))['views'])
  assert len(s)==len(ids)
 else:
  gt=read(source/'scene_gt.json');cal=read(source/'scene_camera.json')
 for i in ids:
  name='%06d.png'%i
  im=load(path/'rgb'/name)[:,:,::-1]
  mask=load(path/'masks'/name)>0
  assert mask.shape==im.shape[:2]==(480,640)
  n,labels,stats,_=cv.connectedComponentsWithStats(mask.astype('uint8'))
  mask=(labels==(1+stats[1:,cv.CC_STAT_AREA].argmax()))
  n,labels,stats,_=cv.connectedComponentsWithStats((~mask).astype('uint8'))
  small=stats[:,cv.CC_STAT_AREA]<=40;small[0]=False
  mask|=small[labels]
  ys,xs=np.nonzero(mask)
  rect=cv.boundingRect(mask.astype('uint8'))
  cx,cy=int(xs.mean()),int(ys.mean())
  a=int(np.clip(cx-96,0,640-192));b=int(np.clip(cy-96,0,480-192))
  sl=np.s_[b:b+192,a:a+192]
  m=mask[sl].astype('uint8')
  assert m.sum()==mask.sum() and m.sum()>240,(name,m.sum())
  r={'rgb':sha(path/'rgb'/name),'mask':sha(path/'masks'/name),'bbox':rect}
  if arm in ['A','K']:
   R,t,K=(np.array(s[name][h]) for h in ['R','t','K'])
  else:
   v=gt[str(i)][0];cam=cal[str(i)]
   R=np.array(v['cam_R_m2c']).reshape(3,3);t=np.array(v['cam_t_m2c']);K=np.array(cam['cam_K']).reshape(3,3)
  K[:2,2]-=[a,b]
  pos=cv.distanceTransform(m,cv.DIST_L2,cv.DIST_MASK_PRECISE)
  neg=cv.distanceTransform(1-m,cv.DIST_L2,cv.DIST_MASK_PRECISE)
  sd=pos-neg-.5*np.sign(pos-neg)
  vals=dict(rgb=im[sl],sd=sd,K=K,R=R,t=t,center=[xs.mean()-a,ys.mean()-b],size=max(rect[2:]),frames=i)
  if arm=='C':
   f=source/'depth'/name;d=load(f)[sl];assert d.dtype==np.uint16
   d=d.astype('float32')*cam['depth_scale']
   # Reject missing depth, mixed contours and neighbourhoods with large jumps.
   valid=(sd>1.25)&(cv.erode(d,None)>0)&((cv.dilate(d,None)-cv.erode(d,None))<26.)
   sm=cv.medianBlur(d,3)
   vals.update(depth=np.where(valid,sm,0).astype('float32'))
   r.update(depth=sha(f),depth_valid=int(valid.sum()),mask_pixels=int(m.sum()))
  records[name]=r;samples.append(vals)
 out=dest/(arm+'.npz')
 np.savez(out,**{q:np.array([s[q] for s in samples]) for q in samples[0]})
 (dest/(arm+'.json')).write_text(json.dumps(dict(item=k,arm=arm,allow_depth='depth' in samples[0],hash=sha(out),images=records),indent=2))
 print(k,arm,len(records),out.stat().st_size)
if __name__=='__main__':
 for k in list(IDs):
  for arm in (sys.argv[1] if len(sys.argv)>1 else 'AKBC'):prep(k,arm)
