"""Solve uncalibrated or calibrated cameras directly from square board patterns visible in the training RGB photos."""
from pathlib import Path
import os,sys,json,math,time
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import cv2 as cv,numpy as np
cv.setNumThreads(1);cv.setRNGSeed(4172)
root=Path(__file__).resolve().parents[1]
def load(k,i):
 f=(root if k=='drill' else root.parent.parent/'手办实测10')/'fit'/k/'rgb'/('%06d.png'%i)
 return cv.imdecode(np.fromfile(f,np.uint8),cv.IMREAD_GRAYSCALE)
def tags(g):
 all=[]
 for t in [cv.adaptiveThreshold(g,255,cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY_INV,71,7),*[(g<u).astype('uint8')*255 for u in [75,110,150,46,175]]]:
  contours,h=cv.findContours(t,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)
  for p in contours:
   area=cv.contourArea(p)
   if not 350<area<21900:continue
   p=cv.approxPolyDP(p,cv.arcLength(p,True)*.034,True)
   if len(p)!=4 or not cv.isContourConvex(p):continue
   q=p[:,0].astype('f');c=q.mean(0)
   if q.min()<3 or q[:,0].max()>636 or q[:,1].max()>476:continue
   lens=np.linalg.norm(q-np.roll(q,1,axis=0),axis=1)
   if lens.min()<8 or lens.max()>155:continue
   if any(np.linalg.norm(c-k[0])<3.6 for k in all):continue
   if cv.contourArea(p,oriented=True)<0:q=q[::-1].copy()
   q=np.roll(q,-(q.sum(1)).argmin(),axis=0)
   can=np.float32([[0,0],[64,0],[64,64],[0,64]])
   H=cv.getPerspectiveTransform(can,q)
   r=cv.warpPerspective(g,H,(64,64),flags=cv.WARP_INVERSE_MAP+cv.INTER_LINEAR)
   black=np.r_[r[6:12,6:-7].ravel(),r[-12:-6,6:-7].ravel(),r[6:-7,6:12].ravel(),r[6:-7,-12:-6].ravel()]
   white=r[17:47,17:47]
   if np.percentile(white,70)-np.percentile(black,75)<32 or np.percentile(black,85)>185:continue
   # Precision on blurred board edges via gradient subpixel corner.
   q0=q.copy()
   cv.cornerSubPix(g,q,(4,4),(-1,-1),(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,30,.01))
   if abs(q-q0).max()>4:q=q0
   H=cv.getPerspectiveTransform(can,q)
   r=cv.warpPerspective(g,H,(64,64),flags=cv.WARP_INVERSE_MAP+cv.INTER_LINEAR)
   ab=np.percentile(r,[15,94])
   code=np.clip((r-ab[0])/max(ab[1]-ab[0],10),0.,1.)
   chip=cv.resize(code[16:48,16:48].astype('f'),(8,8),interpolation=cv.INTER_AREA)
   all.append((q.mean(0),q,chip))
 return sorted(all,key=lambda x:x[0][1])
if __name__=='__main__':
 for k,i in [('cat',389),('duck',913),('ape',268)]:
  print(k,i)
  for j,(c,q,chip) in enumerate(tags(load(k,i))):
   print(j,*c.astype(int),' '.join(str(tuple(map(int,xy))).replace(' ','') for xy in q),''.join(['%x'%int(sum((t>.5)*np.array([8,4,2,1]))) for t in cv.resize(chip,(4,4),interpolation=cv.INTER_AREA)]))
