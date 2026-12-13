"""Fit a single axis of rotation using only RGB silhouettes. Prior is an evenly stepped circle of 72 positions, known file order."""
from geometry import *
def fit(k,a):
 ids=cfg[k]['fit'];frames=[get(k,j) for j in ids];intr=K if a=='K' else k0
 masks=[f['und' if a=='K' else 'm'].astype('uint8') for f in frames]
 w=np.stack([sd(m) for m in masks]);inv=np.linalg.inv(intr);invx=intr[0,0];invz=intr[1,1]
 mid=np.mean([np.mean(np.nonzero(m)[1]) for m in masks]);rgen=np.random.default_rng(111)
 def rays(m):
  # Keep external and internal boundaries. One point about 1 pixel inside the contour.
  y,x=np.where((m>0)&(m<2.3));i=rgen.choice(len(x),30,replace=False)
  return np.c_[x[i],y[i],np.ones(len(i))]@inv.T
 indices=np.arange(32);dirs=np.stack([rays(v) for v in w]).astype('f')
 z=np.linspace(.785,1.215,53,dtype='f')
 p=(dirs[:,:,None,:]*z[None,None,:,None]).reshape(len(ids),-1,3).copy()
 def objective(x):
  cx=(x[0]-intr[0,2])/invx;tilt=x[1]/100;lean=x[2]/100
  R,t=turn(ids,cx,tilt,lean,invx);R=R.astype('f');t=t.astype('f')
  X=((p-t[:,None,:])@R).reshape(-1,3)
  d1=np.full(len(X),1e3,'f');d2=d1.copy()
  for i in range(len(R)):
   proj=(intr@(np.column_stack([R[i],t[i]]))).astype('f')
   m=X@proj[:,:3].T+proj[:,3];uv=m[:,:2]/m[:,2:]
   v=cv.remap(w[i],uv.reshape(32,-1,2),None,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=-60).ravel()
   v.reshape(32,-1)[i]=1e3
   d2=np.minimum(d2,np.maximum(d1,v));d1=np.minimum(d1,v)
  best=np.max((.40*d1+.6*d2).reshape(32,-1,len(z)),axis=2)
  return np.mean(np.hypot(np.minimum(best-0.45,0.),1.)-1)+.00014*(x[1]*x[1]+x[2]*x[2])
 x0=np.array([mid,1.5,0.0])
 trials=[]
 for dim,step in [(0,5),(2,1.2),(1,2.7),(0,1.5),(2,.5),(1,.9),(0,.4),(2,.15)]:
  vals=x0[dim]+np.arange(-2,3)*step
  tests=np.repeat(x0[None],len(vals),axis=0);tests[:,dim]=vals
  scores=[float(objective(v)) for v in tests]
  x0=tests[np.argmin(scores)].copy()
  trials.append([x0.tolist(),min(scores)])
 R,t=turn(ids,(x0[0]-intr[0,2])/invx,x0[1]/100,x0[2]/100,invx)
 dct=dict(K=intr.tolist(),R=R.tolist(),t=t.tolist(),ids=ids,trials=trials)
 (r/'work'/k/('turn-'+a+'.json')).write_text(json.dumps(dct,indent=1))
 print(k,a,'center,tilt,lean',x0,'trial',trials[0],trials[-1],flush=True)
if __name__=='__main__':
 for k in lf:
  for a in 'AK':fit(k,a)
