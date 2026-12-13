"""Controlled nonuniform orbit. Compare only 24 selected angles.
Quantise both methods to the precomputed 15 deg grid. NOT a test of a tracking algorithm.
"""
import numpy as np, math, itertools, json
from pathlib import Path
d=Path(__file__).resolve().parent/'capture09-9ff1b888cf'
v=json.loads((d/'poses.json').read_text(encoding='utf8'))['views']
with np.load(d/'traces.npz',allow_pickle=False) as z:
    groups=z['groups'];p=z['pos']
    ok=z['seen']&(z['cosine']>=.4)
directions=np.array([r[-3:] for r in v])[:,None,:]-p
directions/=np.linalg.norm(directions,axis=2)[:,:,None]
# 24 × 1.25 sec. First half of the orbit in 10s, second half in 20s.
# Also examine rotation of the start position. The first 180 degrees can occur on any side.
def sample(a):
    return (np.floor(a/15+.5).astype(int))%24
out=[]
paircache={}
def metrics(angles):
    az=sample(angles)
    ids=np.unique(az)+4
    assert all(v[i][2]==5 and v[i][1]==15*(i-4) for i in ids)
    single=ok[ids].any(0);dual=np.zeros_like(single)
    for i,j in itertools.combinations(ids,2):
        if (i,j) not in paircache:
            dot=(directions[i]*directions[j]).sum(1)
            paircache[i,j]=ok[i]&ok[j]&(dot>=math.cos(math.radians(75)))&(dot<=math.cos(math.radians(15)))
        dual|=paircache[i,j]
    use=ok[4:].any(0)&(groups=='body')
    return dict(inputAngles=angles.tolist(),bins=(az*15).tolist(),distinctAngles=len(ids),single=round(float(single[use].mean()*100),2),dual=round(float(dual[use].mean()*100),2))
a=np.arange(24)*1.25;angles=np.where(a<=10,a*18,180+(a-10)*9)
for start in range(0,360,15):
    out.append(dict(start=start,time=metrics((angles+start)%360),byAngle=metrics((np.arange(0,360,15)+start)%360)))
print(out[0])
for k in ('time','byAngle'):
    q=np.array([o[k]['dual'] for o in out]);print(k,q.min(),q.max(),q.mean())
(d/'selection.json').write_text(json.dumps(dict(case='idealized, first half 10s second half 20s, 24 time samples vs 24 angle samples, rounded to 15-degree grid. Not a detector.',starts=out),indent=2),encoding='utf8')
