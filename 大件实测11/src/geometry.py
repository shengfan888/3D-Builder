from pathlib import Path
import os,sys,json,hashlib,zipfile
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import numpy as np,cv2 as cv
from fetch import r,s,fn
cv.setNumThreads(1)
sys.path.append(str(r.parent/'开源验证03/authoring/.deps'))
from scipy import optimize,ndimage
read=lambda f:json.loads(f.read_text('utf8'))
cfg=read(r/'list.json')
lf=list(cfg)
lm=r/'lm/source/test/000008';cfg['drill']=read(lm/'split.json')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def load(p):return cv.imdecode(np.fromfile(p,np.uint8),-1)
g=read(s/'calib_pro/intrinsics/rgb_optic.json')
K=np.array([[g['fx'],0,g['cx']],[0,g['fy'],g['cy']],[0,0,1.]],float)
D=np.array([g['distortion'][w] for w in ['k1','k2','p1','p2','k3']])
W=583;H=385
k0=np.array([[W*1.25,0,(W-1)/2],[0,W*1.25,(H-1)/2],[0,0,1.]])
def largest(m):
 n,l,st,c=cv.connectedComponentsWithStats(m.astype('uint8'));b=1+np.argmax(st[1:,4]);return (l==b).astype('uint8')
def und(im):
 return cv.undistort(im,K,D)
def prepare(k,j):
 base=r/'work'/k;base.mkdir(parents=True,exist_ok=True)
 osrc=s/fn(k,j);im=load(osrc)
 assert im.shape==(1155,1749,3)
 c=cv.resize(im,(W,H),interpolation=cv.INTER_AREA)
 # The two training objects are matte dark on a pale background. Only RGB is used here.
 grey=cv.cvtColor(c,cv.COLOR_BGR2GRAY)
 src=(grey<110).astype('uint8');src[:,:60]=0;src[:,-60:]=0
 m=largest(src)
 sd=cv.distanceTransform(m,cv.DIST_L2,cv.DIST_MASK_PRECISE)-cv.distanceTransform(1-m,cv.DIST_L2,cv.DIST_MASK_PRECISE)
 assert m.sum()>9000
 lo=cv.resize(c,(146,96),interpolation=cv.INTER_AREA)
 lmask=largest(cv.cvtColor(lo,cv.COLOR_BGR2GRAY)<110)
 up=cv.resize(lmask.astype('f'),(W,H),interpolation=cv.INTER_LINEAR)>.5
 np.savez(base/f'{j}.npz',rgb=c[:,:,::-1],m=m,sd=sd,und=und(m*255)>127,lmask=up,lr=cv.resize(lo,(W,H),interpolation=cv.INTER_LINEAR)[:,:,::-1])
def sd(m):
 n=m.astype('uint8')
 return cv.distanceTransform(n,cv.DIST_L2,cv.DIST_MASK_PRECISE)-cv.distanceTransform(1-n,cv.DIST_L2,cv.DIST_MASK_PRECISE)
def get(k,j):return dict(np.load(r/'work'/k/f'{j}.npz'))
def raw(k,j):
 f=np.load(s/k/f'{j}.npz')
 y,x=np.divmod(f['idx'],1749)
 return np.column_stack(((x-1)/3.,(y-1)/3.,f['z']))
def official(k,frames,flip=1):
 md=read(s/'pro'/k/'pcd/poses_metric.json')
 mats=np.array([md['T_CO'][f'{k}_{j}_rgb.png'] for j in frames]);inv=np.linalg.inv(mats)
 if flip==0:return mats[:,:3,:3],mats[:,:3,3]
 if flip<0:
  base=np.linalg.inv(np.array(md['T_CO'][f'{k}_0_rgb.png']))[:3,:3]
  inv[:,:3,:3]=base@inv[:,:3,:3].transpose(0,2,1)@base
 return inv[:,:3,:3],inv[:,:3,3]
def turn(frames,cx,tilt,lean,F,sign=-1):
 # Model an ordered full sweep. Translation is in arbitrary radius units.
 axis=np.array([lean,-1.,tilt]);axis=axis/np.linalg.norm(axis)
 X=np.cross([0.,0.,1.],axis);X/=np.linalg.norm(X)
 B=np.stack([X,np.cross(axis,X),axis],axis=1)
 rotations=np.stack([cv.Rodrigues(axis*sign*(q*np.pi/36.))[0]@B for q in frames])
 return rotations,np.tile([cx,0.,1.],(len(frames),1))
def project(k,R,t,mat,correct=True):
 seq=cfg[k]['fit'];views=[get(k,j) for j in seq]
 mn=[];res=[];bad=[];sizes=[]
 for i in range(0,len(seq),4):
  pts=raw(k,seq[i]);u,v,z=pts.T
  use=(views[i]['sd'][np.rint(v).astype(int),np.rint(u).astype(int)]>4)&(z>160)&(z<375)
  pu=pts[use,0:2].copy()
  if correct:pu=cv.undistortPoints(pu,mat,D,P=mat).reshape(-1,2)
  xyz=(np.c_[pu,np.ones(len(pu))]@np.linalg.inv(mat).T)*z[use,None]
  world=(xyz-t[i])@R[i]
  hits=np.zeros(len(world));neg=0
  for a in range(len(seq)):
   coord=world@R[a].T+t[a];q=coord@mat.T
   uv=np.rint(q[:,:2]/q[:,2:]).astype(int);ok=(uv[:,0]>=0)&(uv[:,0]<W)&(uv[:,1]>=0)&(uv[:,1]<H)&(coord[:,2]>0)
   mask=views[a]['und' if correct else 'm'];hits[ok]+=mask[uv[ok,1],uv[ok,0]]
   neg+=np.sum(coord[:,2]<=0)
  mn.append((hits>=.9*len(seq)).mean());res.append(hits.mean()/32);bad.append(neg/len(world)/32)
 return [round(np.mean(a)*100,2) for a in [mn,res,bad]]
def audit(k):
 frames=cfg[k]['fit']
 for sign in [0,1,-1]:
  R,t=official(k,frames,sign)
  a=project(k,R,t,K)
  print(k,sign,'projected points inside >=90% / mean / negative',a,flush=True)
 print('no undistort check',project(k,*official(k,frames,1),K,False),flush=True)
 if k=='dragon':
  raw0=np.load(s/fn(k,0,'depth_npy'));p=np.load(s/k/'0.npz');assert np.array_equal(p['z'],raw0.ravel()[p['idx']])
if __name__=='__main__':
 manifest={i['path']:i for i in read(s/'manifest.json')['files']}
 for k in lf:
  sizes=[];counts=[]
  for j in cfg[k]['fit']+cfg[k]['hold']:
   for kind in ['rgb','masks_rgb','pcd']:
    f=fn(k,j,kind);assert '%08x'%zipfile.crc32((s/f).read_bytes())==manifest[f]['crc32']
   prepare(k,j);m=get(k,j)['m'];sizes.append(cv.boundingRect(m));counts.append(m.sum())
  print(k,np.array(sizes).min(0),np.array(sizes).max(0),min(counts),flush=True)
  audit(k)
