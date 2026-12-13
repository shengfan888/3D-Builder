"""Render a splat preview of the independent structured-light reference in the same optical frame. No reference mesh."""
from scan import *
from score import pack
def render(k,j,reverse=True):
 m=next(u for u in read(out/'center.json') if u['k']==k)
 xf=read(out/(k+('-axischeck.json' if reverse else '-scan.json')))['scores']['W']
 R=np.array(xf['rot']);t=np.array(xf['t'])
 shot=m['shots'][j];cx,cy,side=shot['crop']
 camera=m['rigs']['W']['cameras'][j];G=np.array(camera['R']);T=np.array(camera['t'])
 xyz,normal=plane(k,True);keep=xyz[:,2]>1.2
 if reverse:xyz[:,0]*=-1;normal[:,0]*=-1
 v=(xyz[keep]-t)@R.T@G.T+T
 n=normal[keep]@R.T@G.T
 n/=np.maximum(.0001,np.linalg.norm(n,axis=1)[:,None]);n[np.einsum('ij,ij->i',v,n)>0]*=-1
 uv=cv.projectPoints(v,np.zeros(3),np.zeros(3),K,D)[0].reshape(-1,2)+.5
 N=720;uv=(uv-[cx,cy])*N/side+N/2-.5
 q=np.rint(uv).astype(int);light=.31+.59*np.maximum(0,n@[-.42,-.6,-.68])+.10*np.maximum(0,-n[:,2])
 shade=light[:,None]*np.array([240,227,207])
 depth=np.full((N,N),np.inf);ids=np.full((N,N),-1,'i')
 order=np.argsort(-v[:,2])
 rad=3 if k=='lucy' else 4
 for u in range(-rad,rad+1):
  for w in range(-rad,rad+1):
   if u*u+w*w>rad*rad:continue
   x,y=(q[order]+[u,w]).T
   ok=(x>=0)&(y>=0)&(x<N)&(y<N)
   x=x[ok];y=y[ok];a=order[ok]
   visible=v[a,2]<depth[y,x]
   a=a[visible];x=x[visible];y=y[visible];depth[y,x]=v[a,2];ids[y,x]=a
 img=np.zeros((N,N,3),'uint8');visible=ids>=0
 img[visible]=shade[ids[visible]].clip(0,255).astype('uint8')
 pack(k+('-axis.png' if reverse else '-scanner.png'),img,visible)
 print(k,len(v),visible.sum())
if __name__=='__main__':
 for k,j in [('lucy',0),('dragon',2)]:
  for reverse in [False,True]:render(k,j,reverse)
