"""Read-only geometry and image measurements. No code from the model or project is executed."""
import json,math,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
DELIVERY=ROOT.parent/'交付'
RUN=ROOT.parents[2]/'3D-Builder-Runs'/'jobs'/'figures-07'
E=ROOT/'evidence'
d=(DELIVERY/'Figures07.glb').read_bytes()
sz=int.from_bytes(d[12:16],'little')
gl=json.loads(d[20:20+sz]);BIN=memoryview(d)[28+sz:]
def accessor(i):
    a=gl['accessors'][i];b=gl['bufferViews'][a['bufferView']]
    assert 'byteStride' not in b
    count=a['count']
    return np.frombuffer(BIN, {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=count*{'SCALAR':1,'VEC3':3}[a['type']],offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(count,-1)
def transform(node):
    x,y,z,w=node.get('rotation',[0,0,0,1])
    T=np.eye(4)
    T[:3,3]=node.get('translation',[0]*3)
    T[:3,:3]=np.array([[1-2*y*y-2*z*z,2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*x*x-2*z*z,2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*x*x-2*y*y]])*node.get('scale',[1]*3)
    return T
N=gl['nodes']
geo={};owner={}
def load(i,T,g=None):
    n=N[i];M=T@transform(n);g=g or n['name']
    for c in n.get('children',[]):load(c,M,g)
    if 'mesh' not in n:return
    coords=[]
    for p in gl['meshes'][n['mesh']]['primitives']:
        v=accessor(p['attributes']['POSITION'])
        pts=(v @ M[:3,:3].T + M[:3,3])[:,[0,2,1]]*[1000,-1000,1000]
        coords.append(pts)
    geo[i]=np.concatenate(coords)
    owner[i]=g
for i in gl['scenes'][0]['nodes']:load(i,np.eye(4))
def center(i):
    pts=geo[i];return (pts.min(axis=0)+pts.max(axis=0))/2
def extreme(i,a,sign):
    pts=geo[i];return pts[np.argmax(pts[:,a]*sign)]
def lookup(t):return next(i for i,n in enumerate(N) if n['name']==t)
def header(i):return N[i]['name']
def rect(i):return geo[i].min(axis=0),geo[i].max(axis=0)
def ds(i,j):
    x,y=rect(i);u,v=rect(j)
    return np.linalg.norm(np.maximum(0,np.maximum(u-y,x-v)))
def gaps():
    metrics={}
    for g in ['BLUE','HERO','DOME']:
        for i in sorted(k for k in owner if owner[k]==g):
            if rect(i)[0][2]<16:metrics[header(i)]=round(float(rect(i)[0][2]),4)
    for A,B in [('REGALIA','DOME'),('REGALIA','BLUE'),('HERO','DOME'),('HERO','BLUE')]:
        a=[i for i in geo if owner[i]==A]
        b=[i for i in geo if owner[i]==B]
        bb={k:rect(k) for k in a+b}
        near=[]
        for i in a:
            x,y=bb[i]
            for j in b:
                u,v=bb[j]
                near.append((float(np.linalg.norm(np.maximum(0,np.maximum(u-y,x-v)))),header(i),header(j)))
        metrics[A+'-'+B]=sorted(near)[:3]
    for g in ['BLUE','HERO','DOME','REGALIA']:
        P=np.concatenate([geo[i] for i in geo if owner[i]==g]);metrics[g]=[P.min(axis=0).round(4).tolist(),P.max(axis=0).round(4).tolist()]
    return metrics
def measure():
    out={}
    for img,fname,start,end in [('photo',RUN/'refs/7.jpg',122,1066),('render',DELIVERY/'成图/01-正面.png',119,1110),('fitted',E/'fit-7.png',116,1087)]:
        with Image.open(fname) as f:
            imgx=np.asarray(f)
        assert imgx.shape[:2]==(1440,1080)
        vals=imgx[:,:,:3].astype(float).mean(axis=2)
        results={}
        for threshold in (135,150,165):
            trace=[]
            for row in range(round(start+.533*(end-start)),round(start+.56*(end-start))+1):
                line=vals[row,452:637]
                indices=np.flatnonzero(np.diff(np.r_[0,(line<threshold).astype(int),0])).reshape(-1,2)+452
                runs=[(int(l),int(r-1)) for l,r in indices if r-l>=14]
                if len(runs)>=2 and runs[0][0]<500 and runs[0][1]>510 and runs[1][0]<590:
                    trace.append([row,*runs[0],*runs[1],runs[1][0]-runs[0][1]-1])
            if trace:
                v=np.array(trace)
                results[threshold]={'validRows':len(trace),'rowRange':[trace[0][0],trace[-1][0]],'median':np.median(v,axis=0).tolist(),'gapRange':[int(min(v[:,-1])),int(max(v[:,-1]))]}
        out[img]=results
    return out
if __name__=='__main__':
    P={'clearances':gaps(),'thighScan':measure()}
    print(json.dumps(P,ensure_ascii=False))
    (E/'dimensions.json').write_text(json.dumps(P,indent=2,ensure_ascii=False),'utf8')
    for i in [112,113,157,158,267,338,443,350,401,551,lookup('DOME07_SproutCrown')]:
        print(i,header(i),center(i).round(1),rect(i)[0].round(1),rect(i)[1].round(1))
