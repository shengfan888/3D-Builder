"""Diagnostic on simulation outputs; never runs on the phone or any user file."""
from pathlib import Path
import numpy as np,cv2 as cv,json,math,csv
cv.setNumThreads(1);cv.setRNGSeed(1521)
home=Path(__file__).resolve().parents[1]
r=json.loads((home/'源码'/'拍法.json').read_text('utf8'))['routes']
P=json.loads((home/'画面'/'近物'/'poses.json').read_text())
P.update(json.loads((home/'画面'/'过渡'/'poses.json').read_text()))
def key(s,i):return (('arch' if s=='near' else 'seat')+'2' if not i else s+str(i-1)) if s in ('near','join') else s+str(i)
def view(n):
    path=home/'画面'/('木椅修订' if P[n][0]=='seat' else '过渡' if n.startswith('mid') else '空间' if n.startswith(('line','space')) else '近物')/(n+'.jpg')
    a=cv.imdecode(np.frombuffer(path.read_bytes(),np.uint8),cv.IMREAD_GRAYSCALE)
    k,d=cv.SIFT_create(nfeatures=1600).detectAndCompute(a,None)
    return np.array([pt.pt for pt in k]),d
def run(a,b):
    A,u=view(a);B,v=view(b)
    def links(p,q):
        return {x.queryIdx:x.trainIdx for x,y in cv.BFMatcher().knnMatch(p,q,k=2) if x.distance<.74*y.distance}
    fwd=links(u,v);back=links(v,u)
    xy=[(A[i],B[j]) for i,j in fwd.items() if back.get(j)==i]
    pts=np.array(xy)
    # Known camera poses only for validating synthetic neighbours, with no depth.
    def campt(k,xy):
        _,o,t,lens,_=P[k];o=np.array(o);z=t-o;z/=np.linalg.norm(z)
        x=np.cross(z,[0,0,1]);x/=np.linalg.norm(x)
        y=np.cross(z,x)
        rays=np.column_stack([xy[:,0]-410,xy[:,1]-449,np.full(len(xy),820*lens/36)])@np.array([x,y,z])
        return o,rays,lens
    good=0;mid=0
    if len(pts):
        o,l,_=campt(a,pts[:,0]);p,h,L=campt(b,pts[:,1])
        n=np.cross(l,o-p);q=(np.abs((h*n).sum(1)) / np.linalg.norm(n,axis=1))<2.25
        good=int(sum(q));mid=int(sum(q & (np.abs(pts[:,1]-[410,449])<[243,273]).all(1)))
    return dict(previous=a,next=b,mutual=len(pts),epipolar=good,central=mid)
out=[]
for mode in r:
    for skin in mode['skins']:
        for i in range(1,len(mode['steps'])):
            t=run(key(skin,i-1),key(skin,i));out.append(t)
            print(t['previous'],t['next'],t['mutual'],t['epipolar'],t['central'])
for a,c,b in [('arch3','midArch','arch4'),('seat3','midSeat','seat4'),('near0','midNear','near1'),('join0','midJoin','join1')]:
    unit=[run(a,c),run(c,b)];out.extend(unit)
    print(c,'bridge mid',[(v['epipolar'],v['central']) for v in unit])
with (home/'验证'/'相邻示意视图.csv').open('w',encoding='utf-8-sig',newline='') as f:
    rows=csv.DictWriter(f,fieldnames=list(out[0]));rows.writeheader();rows.writerows(out)

