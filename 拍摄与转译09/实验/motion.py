"""Read only the previous line-of-sight test. No phone data or rendered frames used.
Approximate projected streak of a surface sample over one exposure during an ideal orbit.
The model coordinate scale cancels out. Illustrative stereo error uses an unrelated metric example.
"""
import json,math
from pathlib import Path
import numpy as np
d=Path(__file__).resolve().parent/'capture09-9ff1b888cf'
v=json.loads((d/'poses.json').read_text(encoding='utf8'))['views']
with np.load(d/'traces.npz',allow_pickle=False) as z:
    groups=z['groups'];p=z['pos']-np.array([0,0,400])
    ok=z['seen']&(z['cosine']>=.4)
idx=[i for i,r in enumerate(v) if r[2] in (5,40) and i>=4]
def project(i,angle,points):
    _,az,el,R,*_=v[i]
    a=math.radians(az+angle);b=math.radians(el)
    radial=np.array([math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)])
    side=np.array([math.cos(a),math.sin(a),0.])
    up=np.cross(radial,side)
    return (points@np.array([side,up]).T)/(R-points@radial)[:,None]
# Pick ONE focal length for all simulated stills, maintaining 8% margin each edge
# for sampled figures (plinth not used). Projected streak is proportional to this zoom.
size=np.array([2160.,3840.])
extrema=np.max([np.abs(project(i,0,p)).max(axis=0) for i in idx],axis=0)
f=float(np.min(size*.42/extrema))
tests=[]
for secs in [15,30,45,60]:
    for shutter in [60,125,250]:
        width=360/float(secs*shutter)
        streak=[];all_groups=[]
        for i in idx:
            q=p[ok[i]]
            ds=project(i,width/2,q)-project(i,-width/2,q)
            streak.append(np.linalg.norm(ds,axis=1)*f)
            all_groups.append(groups[ok[i]])
        s=np.concatenate(streak);g=np.concatenate(all_groups)
        def measure(label):
            m=s[g==label]
            return {k:round(x,3) for k,x in zip(['medianPx','p90Px','p95Px','underOnePct'],[*np.percentile(m,[50,90,95]),100*(m<1).mean()])}
        tests.append(dict(seconds=secs,shutterDen=shutter,framesAt30fps=secs*30,arcPerFrameAt30fps=360/(secs*30),observations=int((g=='body').sum()),**{lab:measure(lab) for lab in ['body','hand','ribbons','blue_expression','canopy']}))
assert all(tests[i]['body']['p90Px']>tests[i+1]['body']['p90Px'] for i in [0,1,3,4,6,7,9,10])
assert all(tests[i]['body']['p90Px']>tests[i+3]['body']['p90Px'] for i in range(9))
example=[]
for B in [15,50,100]:
    for zmm in [300,500,1000]:
        example.append(dict(baselineMM=B,depthMM=zmm,rectifiedFocalPx=1600,disparityPx=round(1600*B/zmm,3),first_order_depth_error_MM_for_half_pixel=round(zmm**2*.5/(1600*B),3)))
info=dict(no_new_capture=True,portraitWidthHeight=size.tolist(),sampleBoundaryMarginMin=.08,levels=[5,40],cameraCount=len(idx),focalPx=f,simulations=tests,independentIllustrationOnly=example)
(d/'motion.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
print(f,extrema,tests[0]['observations'])
for r in tests:print(r['seconds'],r['shutterDen'],r['body'],r['hand']['p90Px'],r['ribbons']['p90Px'])
