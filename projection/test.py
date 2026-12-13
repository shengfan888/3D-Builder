"""Synthetic camera/geometry ambiguity. Only numeric points; no personal photos."""
from pathlib import Path
from itertools import product
import sys,csv,hashlib
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
print(sys.version, np.__version__,cv.__version__,hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
P=np.array(list(product((-120.,0.,120.),(-150.,0.,150.),(-60.,60.))),dtype=float)
K=np.array([[1200.,0,539.5],[0,1200.,719.5],[0,0,1.]])
W=640
def camera(x,y,w,h,letter=False):
    sx,sy=W/w,W/h
    if letter:sx=sy=min(sx,sy)
    return np.array([[sx,0,(.5-x)*sx-.5+(W-w*sx)/2],[0,sy,(.5-y)*sy-.5+(W-h*sy)/2],[0,0,1.]])
L=camera(0,0,1080,1440,True)
A=camera(0,0,1080,1440)
C=camera(200,100,800,1200)
def project(s,yaw,k):
    return cv.projectPoints(P*np.array([s,1,1]),np.array([0.,np.deg2rad(yaw),0.]),np.array([0.,0.,760.]),k,None)[0].reshape(-1,2)
def obs(yaw,H):
    p=project(1,yaw,K)@H[:2,:2].T+H[:2,2]
    assert (p>=0).all() and (p<W).all()
    assert np.allclose(p,project(1,yaw,H@K))
    return p
def rmse(d):
    return np.sqrt(np.mean(np.sum(d*d,axis=-1)))
def trial(name,transform,assumed,extra,fit=True,noise=0.,rng=None):
    train=[(0,transform,assumed)]+extra
    data=[obs(y,H) for y,H,k in train]
    if noise:data=[x+rng.normal(0,noise,x.shape) for x in data]
    def residual(scale):return np.array([project(scale,y,k)-x for (y,H,k),x in zip(train,data)])
    if not fit:s=1.
    else:
        grid=np.linspace(.6,1.8,121)
        for _ in range(4):
            s=min(grid,key=lambda u:rmse(residual(u)))
            step=grid[1]-grid[0]
            grid=np.linspace(s-step,s+step,41)
    d=residual(s)
    hold=np.array([project(s,y,L@K)-obs(y,L) for y in (45,115)])
    return dict(case=name,views=len(train),noise_px=noise,width_mm=240*s,width_delta_pct=100*(s-1),
                front_rms_px=rmse(d[0]),train_rms_px=rmse(d),hold45_px=rmse(hold[0]),hold115_px=rmse(hold[1]),hold_rms_px=rmse(hold))
wrong=L@K
recentered=C@K
recentered[:2,2]=319.5
cases=[
    ('letterbox',L,L@K,[]),
    ('stretch_frozen',A,wrong,[],False),
    ('stretch_free',A,wrong,[]),
    ('repeat_front',A,wrong,[(0,A,wrong)]*3),
    ('stretch_fixed_K',A,A@K,[]),
    ('wrong_plus_real',A,wrong,[(-62,L,L@K)]),
    ('fixed_plus_real',A,A@K,[(-62,L,L@K)]),
    ('crop_wrong_center',C,recentered,[]),
    ('crop_fixed_K',C,C@K,[])]
def write(name,rows):
    with Path(__file__).with_name(name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader()
        for r in rows:w.writerow({k:round(v,7) if isinstance(v,(float,np.floating)) else v for k,v in r.items()})
rows=[trial(*c) for c in cases]
write('cases.csv',rows)
assert rows[2]['front_rms_px']<1e-4 and rows[2]['hold_rms_px']>10 and abs(rows[2]['width_mm']-320)<.001
assert abs(rows[2]['width_mm']-rows[3]['width_mm'])<.001
assert all(rows[i]['train_rms_px']<1e-6 and rows[i]['hold_rms_px']<1e-6 for i in [0,4,6,8])
for r in rows:print(r)
noisy=[]
for seed in range(20):
    for i in (2,4,5,6):
        noisy.append(dict(seed=seed,**trial(*cases[i],noise=.6,rng=np.random.default_rng(seed))))
write('noise.csv',noisy)
for i in (2,4,5,6):
    sample=[r for r in noisy if r['case']==cases[i][0]]
    print(cases[i][0],{k:np.round(np.quantile([s[k] for s in sample],[0,.5,1]),4).tolist() for k in ('width_delta_pct','train_rms_px','hold_rms_px')})
print('PASS')
