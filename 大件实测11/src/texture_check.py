"""Exploratory: are the places of pronounced change in the normal map also places of high image contrast?"""
from score import *
from scipy.stats import spearmanr
def field(x):
 x=cv.GaussianBlur(x,(0,0),.9)
 dx=cv.Sobel(x,-1,1,0,ksize=3);dy=cv.Sobel(x,-1,0,1,ksize=3)
 return cv.GaussianBlur(np.sqrt(np.sum(dx**2+dy**2,axis=2)),(0,0),1.25)
def run2():
 arr=[]
 for k in lf:
  arms='CHWS'
  renders={}
  for a in arms:
   p=r/('direct' if a=='S' else 'center')/(k+'-'+a)
   assert sha(p/'observed.npz')==read(p/'verify-seal.json')['outputs']['observed.npz']
   with np.load(p/'observed.npz') as f:renders[a]=(f['depth'],f['normals'])
  for j,fr in enumerate(cfg[k]['hold']):
   _,rgb,m,_,_=record(k,fr)
   common=np.logical_and.reduce([m]+[z[j]>0 for z,n in renders.values()])
   inside=sd(common)>6
   assert inside.sum()>1000
   target=field(rgb.astype('f'))[inside]
   def top(q,t=.15):
    n=max(1,int(t*len(q)))
    idx=np.zeros(len(q),bool);idx[np.argpartition(q,-n)[-n:]]=True
    return idx
   for a,(z,n) in renders.items():
    u=field(n[j])[inside]
    x0,y0,w0,h0=cv.boundingRect(m.astype('uint8'))
    bottom=np.arange(m.shape[0])[:,None]>=y0+.85*h0
    drawn=z[j]>0;err=drawn^m
    floor_share=100*int((err&bottom).sum())/int(err.sum())
    upper_iou=100*int(((drawn&m)&~bottom).sum())/int(((drawn|m)&~bottom).sum())
    row=dict(subject=k,frame=fr,arm=a,bottom15_share=floor_share,upper85_iou=upper_iou,interior=int(inside.sum()),spearman=float(spearmanr(u,target).statistic))
    for t in [10,15,20]:
     row['overlap'+str(t)]=float(np.mean(top(target,t/100)[top(u,t/100)]))*100
    arr.append(row)
  for a in arms:
   z=[row for row in arr if row['arm']==a and row['subject']==k]
   print(k,a,*[round(np.mean([v[q] for v in z]),3) for q in ['interior','spearman','overlap10','overlap15','overlap20']])
 with (data/'internal.csv').open('w',newline='',encoding='utf-8-sig') as file:
  w=csv.DictWriter(file,fieldnames=arr[0]);w.writeheader();w.writerows(arr)
 for a,b in [('S','W'),('H','W'),('S','H')]:
  for name in ['spearman','overlap15']:
   x,y=(np.array([v[name] for v in arr if v['arm']==i]) for i in (a,b))
   print(a,b,name,int((x>y).sum()),'of',len(y))
if __name__=='__main__':run2()
