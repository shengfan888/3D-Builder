"""Colour-only route. Build an image dictionary for visible printed markers. No annotated camera used for A."""
from board import *
from itertools import combinations
coords=np.float32([(x,y) for y in range(6) for x in range(6) if x in (0,5) or y in (0,5)])
quad=np.float32([[-1,-1],[1,-1],[1,1],[-1,1]])*.406
g=coords[:,None,:]+quad[None]-2.5
ref={}
def record(k,i,match):
 obs=tags(load(k,i))
 for j,x,y,r in match:
  ref[int(np.flatnonzero((coords==[x,y]).all(1))[0])]=np.rot90(obs[j][2],r)
# Template taken only from the RGB pictures of the board in the training split. Unit cell pitch, not physical millimetres.
record('cat',389,[(0,5,0,0),(3,5,1,0),(4,0,1,0),(5,0,2,0),(6,0,3,0),(7,0,4,0),(8,5,4,0)]+[(9+i,i,5,0) for i in range(6)])
record('duck',913,[(0,0,0,1),(4,3,0,1),(6,4,0,1),(11,5,2,1),(12,5,3,1)])
record('ape',268,[(9,2,0,2)])
def decode(obs):
 # Seed from two template readings; all inliers must fit the *same* projective transform.
 nq=len(obs)
 measured=np.array([v[1] for v in obs],np.float32)
 pos=np.array([np.roll(measured,-i,axis=1) for i in range(4)]).transpose(1,0,2,3)
 chips=np.array([[np.rot90(q[2],i) for i in range(4)] for q in obs])
 cost=np.full((nq,4,len(g)),.6)
 for key in ref:cost[:,:,key]=np.mean(abs(chips-ref[key]),axis=(2,3))
 flat=np.argsort(cost.reshape(nq,-1),axis=1)[:,:3]
 seeds=sorted((cost[j,a,b],j,a,b) for j,r in enumerate(flat) for h in r for a,b in [divmod(h,len(g))] if cost[j,a,b]<.205)
 def match(H,delta):
  xy=cv.perspectiveTransform(measured.reshape(1,-1,2),H).reshape(-1,4,2)
  co=xy.mean(1)+2.5
  key=((co[:,None]-coords)**2).sum(2).argmin(1)
  rot=xy.sum(2).argmin(1);ix=np.arange(len(obs))
  err=np.linalg.norm(xy[ix[:,None],(rot[:,None]+np.arange(4))%4]-g[key],axis=2)
  good=(err.max(1)<delta)&(err.mean(1)<delta*.62)
  agree=cost[ix,rot,key];support=(good*(.4+np.maximum(0,1.0-agree*4))).sum()
  return support,[(j,rot[j],key[j],float(agree[j])) for j in ix[good]]
 best=0;links=[]
 for p,q in combinations(seeds[:25],2):
  s,i,a,b=p;h,j,c,d=q
  if i==j or b==d or np.linalg.norm(coords[b]-coords[d])<1.3:continue
  H,_=cv.findHomography(np.concatenate((pos[i,a],pos[j,c])),np.concatenate((g[b],g[d])))
  if H is None:continue
  score,matched=match(H,.29)
  if score>best:best=score;links=matched
  if best>nq*1.06:break
 if len(links)<2:return [],[],[]
 for threshold in [.22,.145,.115]:
  A=np.concatenate([pos[i,a] for i,a,b,_ in links]);B=np.concatenate([g[b] for i,a,b,_ in links])
  H,_=cv.findHomography(A,B,cv.RANSAC,.048)
  if H is None:break
  score,m=match(H,threshold)
  if len(m)<2:break
  links=m
 X=np.concatenate([g[b] for i,a,b,_ in links])
 Y=np.concatenate([pos[i,a] for i,a,b,_ in links])
 return np.c_[X,np.zeros(len(X),'f')],Y,links
def measure(k):
 names=sorted(f.name for f in (root/'fit'/k/'rgb').glob('*.png'))
 data={}
 for name in names:
  obs=tags(load(k,int(name[:-4])))
  X,Y,links=decode(obs)
  if not links:
   print('FAILED:',name,flush=True);continue
  score=np.mean([p[-1] for p in links])
  data[name]=(X,Y)
  if len(links)<5 or score>.18:print(k,name,'low',len(obs),len(links),round(score,2),flush=True)
 return data
def estimate(k):
 data=measure(k)
 print(k,'usable',len(data),'mean tags',np.mean([len(t[0])/4 for t in data.values()]),flush=True)
 fixed=cv.CALIB_FIX_K1|cv.CALIB_FIX_K2|cv.CALIB_FIX_K3|cv.CALIB_ZERO_TANGENT_DIST
 keys=list(data);X=[data[u][0] for u in keys];Y=[data[u][1] for u in keys]
 camera=np.array([[640.,0.,319.5],[0.,640.,239.5],[0.,0.,1.]])
 masks=[np.ones(len(x),bool) for x in X]
 for iteration in range(3):
  mse,camera,d,r,t=cv.calibrateCamera([x[q] for x,q in zip(X,masks)],[y[q] for y,q in zip(Y,masks)],(640,480),camera,None,flags=fixed|cv.CALIB_USE_INTRINSIC_GUESS|cv.CALIB_USE_LU)
  print(k,iteration,round(mse,3),camera[:2].round(3).ravel().tolist(),flush=True)
  for i,(x,y) in enumerate(zip(X,Y)):
   error=np.linalg.norm(cv.projectPoints(x,r[i],t[i],camera,None)[0].reshape(-1,2)-y,axis=1)
   sel=error<(2.3 if iteration==0 else 1.65)
   if sel.sum()>=8:masks[i]=sel
 outdir=root/'fit'/k
 for arm in ['A','K']:
  K=camera if arm=='A' else np.array([[572.4114,0,325.2611],[0,573.57043,242.04899],[0,0,1.]])
  views={};errs=[];C=[]
  for i,name in enumerate(keys):
   x=X[i][masks[i]];y=Y[i][masks[i]]
   ok,rvec,tr=cv.solvePnP(x,y,K,None,flags=cv.SOLVEPNP_ITERATIVE);assert ok
   err=np.linalg.norm(cv.projectPoints(x,rvec,tr,K,None)[0].reshape(-1,2)-y,axis=1)
   R=cv.Rodrigues(rvec)[0];C.append((-R.T@tr).ravel())
   views[name]=dict(K=K.tolist(),R=R.tolist(),t=tr.ravel().tolist(),corners=len(x),median=float(np.median(err)))
   errs.extend(err)
   if np.median(err)>1.25:print('BAD',k,arm,name,len(x),round(float(np.median(err)),2))
  stats=dict(views=views,median=float(np.median(errs)),n=len(views),corners=len(errs))
  (outdir/('board-'+arm+'.json')).write_text(json.dumps(stats,indent=2))
  print(k,arm,len(errs),'median',round(stats['median'],3),'range',np.percentile(C,[0,100],axis=0).round(2).tolist(),flush=True)
if __name__=='__main__':
 for k in sys.argv[1:]:estimate(k)
