"""Only the selected arm's input arrays enter the read-only Blender job."""
from geometry import *
out=r/'evidence'
arms=lambda k:('AKBCL' if k=='drill' else 'AKBCRTL')
# T = turntable fitted using ordered images and K, with the published distance, plus depth. R = same without depth.
def rig(k,a,frames):
 if k=='drill':
  if a in 'AK':
   q=read(r/'lm/fit/drill'/f'board-{a}.json')['views']
   return [np.array([q[f'{j:06}.png'][f] for j in frames]) for f in ['R','t','K']]
  gt=read(lm/'scene_gt.json');cal=read(lm/'scene_camera.json')
  return np.array([gt[str(j)][0]['cam_R_m2c'] for j in frames]).reshape(-1,3,3),np.array([gt[str(j)][0]['cam_t_m2c'] for j in frames]),np.array([cal[str(j)]['cam_K'] for j in frames]).reshape(-1,3,3)
 if a in 'BCL':
  R,t=official(k,frames,-1)
  return R,t,np.repeat(K[None],len(frames),axis=0)
 d=read(r/'work'/k/('turn-'+('A' if a=='A' else 'K')+'.json'))
 mat=np.array(d['K']);u,b,c=d['trials'][-1][0];R,t=turn(frames,(u-mat[0,2])/mat[0,0],b/100,c/100,mat[0,0])
 if a in 'RTPHJW':
  md=read(s/'pro'/k/'pcd/poses_metric.json')
  axis=np.array(md['axis_u_camera']);pt=np.array(md['axis_point_c_mm_camera']);t=t*(pt[2]-axis[2]*pt[1]/axis[1])
 return R,t,np.repeat(mat[None],len(frames),axis=0)
def readrgb(k,j,a):
 if k=='drill':
  p=r/'lm/fit/drill';name=f'{j:06}.png';m=load(p/'masks'/name);rgb=load(p/'rgb'/name)[:,:,::-1]
  if a=='L':
   def low(x):return cv.resize(cv.resize(x,(160,120),interpolation=cv.INTER_AREA),(640,480),interpolation=cv.INTER_LINEAR)
   m=low(m);rgb=low(rgb)
  m=largest(cv.morphologyEx((m>127).astype('uint8'),cv.MORPH_CLOSE,np.ones((3,3),'uint8')))
  # Patch tiny pinholes inside the RGB segmentation, not the spaces between parts.
  _,labels,st,_=cv.connectedComponentsWithStats(1-m)
  small=st[:,4]<40;small[0]=False;m[small[labels]]=1
  return rgb,m
 v=get(k,j)
 if a=='A':return v['rgb'],v['m']
 if a=='L':return und(v['lr']),largest(und(v['lmask'].astype('uint8')*255)>127)
 return und(v['rgb']),v['und'].astype('uint8')
def depth(k,j,m,dist):
 if k=='drill':
  d=load(lm/'depth'/f'{j:06}.png').astype('f')
  valid=(dist>1.25)&(cv.erode(d,None)>0)&((cv.dilate(d,None)-cv.erode(d,None))<26.)
  return np.where(valid,cv.medianBlur(d,3),0).astype('f')
 p=raw(k,j);q=cv.undistortPoints(p[:,:2].copy(),K,D,P=K).reshape(-1,2)
 x,y=np.rint(q).astype(int).T;z=p[:,2]
 keep=(x>=0)&(y>=0)&(x<W)&(y<H)&(z>155)&(z<380)
 x,y,z=x[keep],y[keep],z[keep]
 keep=dist[y,x]>1.8;x,y,z=x[keep],y[keep],z[keep]
 d=np.zeros(m.shape,'f');d[y,x]=z
 # Reject isolated measurements and local depth discontinuities. Do not inpaint large holes.
 nearest,ix=ndimage.distance_transform_edt(d==0,return_indices=True)
 v=d[tuple(ix)];md=cv.medianBlur(v,5)
 inlier=(d>0)&(abs(d-md)<2.6)&(cv.boxFilter((d>0).astype('f'),-1,(7,7),normalize=False)>=4)
 nearest,ix=ndimage.distance_transform_edt(~inlier,return_indices=True)
 loc=md[tuple(ix)];sm=cv.medianBlur(loc,3);span=cv.dilate(sm,None)-cv.erode(sm,None)
 return np.where((dist>1.6)&(nearest<=2.4)&(span<7.),sm,0.).astype('f')
def prepare_arm(k,a):
 frames=cfg[k]['fit'];R,t,KK=rig(k,a,frames);dest=out/k;dest.mkdir(exist_ok=True,parents=True)
 data=[];mstat=[]
 for i,j in enumerate(frames):
  im,m=readrgb(k,j,a);D0=sd(m);D0-=np.sign(D0)*.5
  x,y,w,h=cv.boundingRect(m);cx=x+w//2;cy=y+h//2
  assert max(w,h)<390,(k,j,w,h)
  n=408;u=cx-n//2;v=cy-n//2;mat=KK[i].copy();mat[:2,2]-=[u,v]
  def crop(q,bg=0):
   a=np.full((n,n)+q.shape[2:],bg,q.dtype)
   L=max(0,u);T=max(0,v);H=min(q.shape[0],v+n);W=min(q.shape[1],u+n)
   a[T-v:H-v,L-u:W-u]=q[T:H,L:W];return a
  yy,xx=np.nonzero(m)
  row=dict(rgb=crop(im),sd=crop(D0,-16),K=mat,R=R[i],t=t[i],center=[xx.mean()-u,yy.mean()-v],size=max(w,h),frames=j)
  ndepth=0
  if a in 'CT':
   row['depth']=crop(depth(k,j,m,D0));ndepth=int((row['depth']>0).sum())
  data.append(row)
  mstat.append(dict(frame=j,mask_px=int(m.sum()),used_depth=ndepth,bbox=[x,y,w,h]))
 p=dest/(a+'.npz');np.savez(p,**{f:np.array([z[f] for z in data]) for f in data[0]})
 stats=dict(arm=a,key=k,hash=sha(p),images=mstat,depth_pct=100*sum(u['used_depth'] for u in mstat)/sum(u['mask_px'] for u in mstat))
 (dest/(a+'.json')).write_text(json.dumps(stats,indent=1))
 print(k,a,round(p.stat().st_size/2**20,1),round(stats['depth_pct'],2),flush=True)
if __name__=='__main__':
 for k in cfg:
  for a in arms(k):prepare_arm(k,a)
