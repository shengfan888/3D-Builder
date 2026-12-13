"""Diagnose the exact point decision before field and vertex smoothing.
Select points halfway from W to the farther synthetic S where W is >=1 mm in front.
S is a target for this experiment only, not ground truth."""
from measure import *
def project_to_world(cam,u,v,z):
 R=np.array(cam['R']);mat=np.array(cam['K']).reshape(3,3)
 pts=np.c_[u,v,np.ones(len(u))]@np.linalg.inv(mat).T
 k1,k2,_,_,k3=cam['dist'];y=pts[:,:2].copy()
 for _ in range(7):
  rr=(pts[:,:2]**2).sum(1);pts[:,:2]=y/(1+rr*(k1+rr*(k2+k3*rr)))[:,None]
 return (pts*z[:,None]-np.array(cam['t']))@R
def classify(world,ev,sim,w):
 if len(world)==0:raise ValueError()
 P=ev['R']@w['axes'];T=ev['R']@w['center']+ev['t']
 masks=[];free=[];real=[]
 for i,(A,b,intr) in enumerate(zip(P,T,ev['K'])):
  pts=world@A.T+b;z=pts[:,2]
  u,v=np.clip((pts@intr.T)[:,:2]/z[:,None],.01,406.99).T
  x,y=u.astype('i'),v.astype('i');a=u-x;c=v-y
  img=ev['sd'][i]
  sd=(img[y,x]*(1-a)+img[y,x+1]*a)*(1-c)+(img[y+1,x]*(1-a)+img[y+1,x+1]*a)*c
  masks.append((sd+.32)*z/intr[0,0])
  xi,yi=(u+.5).astype(int),(v+.5).astype(int)
  for store,src in [(free,sim),(real,ev['depth'])]:
   d=src[i,yi,xi];store.append(np.where((sd>1.2)&(d>0),d-z,-1000.))
 M=np.partition(np.stack(masks,axis=1),(1,2,7),axis=1)
 hull=(.72*M[:,1]+.28*M[:,2])>0
 protect=M[:,7]<=2.7
 return hull,protect,{key:-np.partition(-np.stack(x,axis=1),2,axis=1)[:,2] for key,x in [('S',free),('actual',real)]}
def run():
 rows=[]
 for k in lf:
  with np.load(r/'evidence'/k/'W.npz') as f:ev=dict(f)
  with np.load(base/'probe/evidence'/k/'W.npz') as f:sim=f['depth']
  w0=observe(k,'W');s0=observe(k,'S')
  for j,fr in enumerate(cfg[k]['hold']):
   _,_,mask,_,_=record(k,fr)
   w=w0.z[j];s=s0.z[j];common=sd(mask&(w>0)&(s>0))>6
   x0=common&(s-w>=1)
   v,u=np.where(x0)
   world=project_to_world(w0.cam['cameras'][j],u,v,(s[v,u]+w[v,u])*.5)
   hull,protect,info=classify(world,ev,sim,w0.meta)
   for tag,q in info.items():
    for tol in (3.45,.5):
     yes=q>tol
     a=dict(subject=k,frame=fr,source=tag,tol_mm=tol,interior=int(common.sum()),W_front_1=int(x0.sum()),inside_hull=int(hull.sum()),insufficient=int((hull&~yes).sum()),protected=int((hull&yes&protect).sum()),carved=int((hull&yes&~protect).sum()))
     assert a['inside_hull']==a['insufficient']+a['protected']+a['carved']
     rows.append(a)
  for tag in ('S','actual'):
   for tol in (3.45,.5):
    select=[u for u in rows if u['subject']==k and u['source']==tag and u['tol_mm']==tol]
    sums=np.array([sum(t[q] for t in select) for q in ['interior','W_front_1','inside_hull','insufficient','protected','carved']])
    print(k,tag,tol,sums.tolist(),np.round(100*sums[3:]/sums[2],2), 'veto',round(100*sums[4]/max(1,sums[4]+sums[5]),2))
 table('修剪决策',rows)
if __name__=='__main__':run()
