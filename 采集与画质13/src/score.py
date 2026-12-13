"""Numerical tests only. Compare exact coordinates against originals and camera/depth priors.
No input image, pose estimate, seal or production rule is modified."""
import os
for name in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS']:os.environ[name]='1'
from pathlib import Path
import csv,json
import numpy as np,cv2 as cv
cv.setNumThreads(1)
root=Path(__file__).resolve().parents[1];project=root.parent
cache=root/'cache';out=root/'结果'
read=lambda p:json.loads(p.read_text('utf8'))
records=read(out/'样本.json')
arms=['source','cubic','unsharp','general','wdn']
def table(name,rows):
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def get(key,d,cond='jpeg'):
 a=np.fromfile(cache/(key+'.rgb'),dtype='uint8').reshape(d,d,3)
 b=np.fromfile(cache/(key+'-'+cond+'.scores'),dtype='uint8').reshape(4,d,d,3)
 return [a,*b]
def gray(x):return cv.cvtColor(x,cv.COLOR_RGB2GRAY)
def edge(x):
 y=gray(x).astype('f')
 z=cv.GaussianBlur(y,(0,0),.9)
 u=cv.Sobel(z,-1,1,0);v=cv.Sobel(z,-1,0,1)
 return np.hypot(u,v)[32:-32,32:-32]
def top(x,p=.10):
 v=x.ravel();n=int(p*len(v));z=np.zeros(len(v),bool)
 z[np.argpartition(v,-n)[-n:]]=True
 return z
def closeup():
 rows=[]
 for e in records:
  if 'x' not in e:continue
  for cond in ['scale','jpeg']:
   pics=get(e['id'],e['size'],cond)
   ref=pics[0];g0=edge(ref)
   for a,p in zip(arms[1:],pics[1:]):
    g1=edge(p)
    psnr=cv.PSNR(p[32:-32,32:-32],ref[32:-32,32:-32])
    row=dict(region=e['id'],condition=cond,method=a,psnr=float(psnr),gradient_strength_ratio=float(g1.mean()/g0.mean()),gradient_corr=float(np.corrcoef(g1.ravel(),g0.ravel())[0,1]))
    for v in [5,10,20]:row['top'+str(v)]=float(top(g0,v/100)[top(g1,v/100)].mean()*100)
    rows.append(row)
 table('原片局部对照',rows)
 for c in ['scale','jpeg']:
  for a in arms[1:]:
   f=[v for v in rows if v['condition']==c and v['method']==a]
   print(c,a,*(round(np.mean([v[q] for v in f]),3) for q in list(f[0])[3:]))
  for a in arms[2:]:
   print(c,a,'top10 > cubic',np.sum(np.array([v['top10'] for v in rows if v['condition']==c and v['method']==a])>np.array([v['top10'] for v in rows if v['condition']==c and v['method']=='cubic'])))
def load(k):
 with np.load(project/'大件实测11/evidence'/k/('C.npz' if k=='drill' else 'W.npz')) as f:
  frames=f['frames'];m=f['sd']>4
  if k=='drill':c=f['K'];R=f['R'];t=f['t'];z=f['depth']
  else:
   base=project/'细节诊断12/probe/evidence'/k
   cams=read(base/'cameras.json')['cameras']['fit']
   c=np.array([v['K'] for v in cams]).reshape(-1,3,3);R=np.array([v['R'] for v in cams]);t=np.array([v['t'] for v in cams])
   z=np.fromfile(base/'cameras.json.fit','<f').reshape(32,408,408)
   assert np.allclose(c,f['K'])
 # Choose relative viewpoints from a camera trajectory alone, before matching.
 dirs=-np.einsum('nji,nj->ni',R,t);dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
 angle=np.rad2deg(np.arccos(np.clip(dirs@dirs.T,-1.,1.)))
 pairs=sorted((abs(angle[i,j]-12),i,j) for i in range(32) for j in range(i+1,32) if 6<=angle[i,j]<=18)
 chosen=[];lim=np.zeros(32)
 for _,i,j in pairs:
  if max(lim[i],lim[j])<3:
   chosen.append((i,j));lim[[i,j]]+=1
  if len(chosen)==32:break
 assert len(chosen)>10
 return frames,c,R,t,m,z,angle,chosen
def check(k,rows,thr):
 idx,K,R,t,mask,z,angle,pairs=load(k)
 sift=cv.SIFT_create(contrastThreshold=thr)
 bf=cv.BFMatcher(cv.NORM_L2)
 def getfeatures(im,msk):
  kp,ft=sift.detectAndCompute(gray(im),msk.astype('uint8')*255)
  if not kp:return np.zeros((0,2)),np.zeros((0,128),'f')
  # Avoid double-counting multiple dominant orientations of the same keypoint.
  coords=np.array([p.pt for p in kp])
  ix=np.unique(np.rint(coords).astype(int),return_index=True,axis=0)[1]
  return coords[ix],ft[ix]
 def match(a,b):
  if min(len(a),len(b))<2:return {}
  return {x.queryIdx:x.trainIdx for x,y in bf.knnMatch(a,b,k=2) if x.distance<.8*y.distance}
 def err(x,y,i,j):
  loc=np.rint(x).astype(int);obs=z[i,loc[:,1],loc[:,0]]
  world=((np.c_[x,np.ones(len(x))]@np.linalg.inv(K[i]).T)*obs[:,None]-t[i])@R[i]
  other=world@R[j].T+t[j];h=other@K[j].T
  uv=h[:,:2]/np.maximum(1.e-7,h[:,2:])
  return np.linalg.norm(y-uv,axis=1),obs,other[:,2]
 keys=[[getfeatures(pic,mask[i]) for pic in get(k+'_'+str(i),408)] for i in range(32)]
 for i,j in pairs:
  for ia,a in enumerate(arms):
   x,dx=keys[i][ia];y,dy=keys[j][ia];f=match(dx,dy);rev=match(dy,dx)
   v=np.array([(p,q) for p,q in f.items() if rev.get(q)==p],int).reshape(-1,2)
   X=x[v[:,0]];Y=y[v[:,1]]
   e1,zi,zj1=err(X,Y,i,j);e2,zj,zi1=err(Y,X,j,i)
   measurable=(zi>0)&(zj>0)&(zi1>0)&(zj1>0)
   ok=measurable&(np.maximum(abs(zj1-zj),abs(zi1-zi))<=(15 if k=='drill' else 4))
   stats=dict(object=k,first=int(idx[i]),second=int(idx[j]),angle=round(float(angle[i,j]),4),contrast=thr,method=a,kp1=len(x),kp2=len(y),matches=len(v),measurable=int(measurable.sum()))
   for tol in (2,3,5):
    stats['valid'+str(tol)]=int(np.sum(ok&(np.maximum(e1,e2)<=tol)))
   rows.append(stats)
def report(rows):
 for thr in sorted(set(w['contrast'] for w in rows)):
  for k in ['lucy','dragon','drill','all']:
   for a in arms:
    rr=[o for o in rows if o['contrast']==thr and (k=='all' or k==o['object']) and o['method']==a]
    print(thr,k,len(rr),a,*(sum(u[q] for u in rr) for q in ['matches','measurable','valid2','valid3','valid5']))
if __name__=='__main__':
 closeup()
 rows=[]
 for threshold in (.012,.024):
  for k in ['lucy','dragon','drill']:check(k,rows,threshold)
 table('跨视角匹配',rows);report(rows)
