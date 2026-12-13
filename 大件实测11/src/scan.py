"""Post-build cross-sensor check: point cloud versus the delivered GLBs. No mesh reference used for fitting."""
from geometry import *
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import itertools,struct
diag=r/'inspect';out=r/'交付/data';out.mkdir(exist_ok=True,parents=True)
def plane(k,with_normals=False):
 p=s/'revopoint'/k/'fuse.ply';body=p.read_bytes()
 rec=next(a for a in read(s/'manifest.json')['files'] if a['path']=='revopoint/'+k+'/fuse.ply')
 assert '%08x'%zipfile.crc32(body)==rec['crc32']
 xyz=np.frombuffer(body.split(b'end_header\n',1)[1],'<f4').reshape(-1,7)[:,:3].astype('d')
 rng=np.random.default_rng(1188);v=xyz[rng.choice(len(xyz),6500)]
 P,Q,U=v[rng.integers(0,len(v),(3,850))];N=np.cross(Q-P,U-P);N/=np.maximum(1e-7,np.linalg.norm(N,axis=1,keepdims=True))
 vals=np.abs(v@N.T-(P*N).sum(1));i=np.argmax(((vals<.38).sum(0))*(np.linalg.norm(N,axis=1)>.9))
 n=N[i];c=P[i]
 for _ in range(4):
  ok=abs((xyz-c)@n)<.42;sel=xyz[ok];c=sel.mean(0);_,_,V=np.linalg.svd(sel-c,full_matrices=False);n=V[-1]
 if np.median((xyz-c)@n)<0:n=-n
 R=np.stack([V[0],np.cross(n,V[0]),n])
 y=(xyz-c)@R.T
 if with_normals:
  raw=np.frombuffer(body.split(b'end_header\n',1)[1],'<f4').reshape(-1,7)
  return y,raw[:,3:6].astype('d')@R.T
 print(k,'n',np.round(n,2),'plane',round(ok.mean(),2),'z',np.round(np.percentile(y[:,2],[0,5,10,15,25,50,90,98,99.9,100]),2),'size',np.ptp(y,axis=0).round(2))
 print('hist',np.histogram(y[:,2],np.arange(-30,136,5))[0].tolist())
 for start in [-25,-15,-10,-5,-2,-1,0,.5,1,2,3,4,5,10,20,40,60,80,100]:
  a=y[(y[:,2]>start)&(y[:,2]<start+(1 if -2<=start<4 else 5))]
  if len(a)>15:print(start,len(a),np.ptp(a,axis=0).round(1),np.median(a,axis=0).round(1))
 return y
if __name__=='__main__':
 for k in lf:plane(k)
