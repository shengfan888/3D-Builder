"""Read-only input checks, and alternative 4-shot combinations within the 8 proposals."""
import sys,json,hashlib,math,itertools
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent;root=here.parents[1]
d=here/(sys.argv[1] if len(sys.argv)>1 else 'capture09-9ff1b888cf')
info=json.loads((d/'poses.json').read_text('utf8'));v=info['views']
report=json.loads((d/'report.json').read_text('utf8'))
ids={r[0]:i for i,r in enumerate(v)}
with np.load(d/'traces.npz',allow_pickle=False) as z:
    grp=z['groups'];P=z['pos'];seen=z['seen'];cos=z['cosine']
u=seen&(cos>=.4);exposed=u[4:].any(0)
groups=['body','main_face','main_eyes','hair','hand','sleeves','ribbons','lifted_foot','rear_heel','blue_expression','blue_hands','butterfly','basket','canopy','soles','saucer']
q={t:(grp==t)&exposed for t in groups}
extra=report['views']['plus8'][4:]
cand=[ids[t] for t in extra];directions={}
for i in list(range(4))+cand:
    ray=v[i][-3:]-P;directions[i]=ray/np.linalg.norm(ray,axis=1)[:,None]
pairs={}
for i,j in itertools.combinations(list(range(4))+cand,2):
    dot=np.sum(directions[i]*directions[j],axis=1)
    pairs[i,j]=u[i]&u[j]&(dot>=math.cos(math.radians(75)))&(dot<=math.cos(math.radians(15)))
rows=[]
for ix in itertools.combinations(cand,4):
    cams=list(range(4))+list(ix)
    f=u[cams].any(0);h=np.logical_or.reduce([pairs[i,j] for i,j in itertools.combinations(cams,2)])
    area=lambda m:round(100*m[q['body']].mean(),2)
    equal=lambda m:round(100*np.mean([m[q[t]].mean() for t in groups if t!='body']),2)
    names=['A0'+str(cand.index(i)+1) for i in ix]
    rows.append(dict(choose=names,visible=area(f),dual=area(h),mean_visible=equal(f),mean_dual=equal(h)))
print('top',[(k,max(rows,key=lambda r:r[k])) for k in rows[0] if k!='choose'])
photos={}
for j in range(4,8):
    f=root.parent/'3D-Builder-Runs/jobs/figures-07/refs'/(str(j)+'.jpg')
    with Image.open(f) as im:
        ex=im.getexif()
        photos[j]={'size':im.size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'exifItems':len(ex),'estimatedYaw':v[j-4][1]%360,'estimatedElevation':v[j-4][2]}
ordered=sorted((p['estimatedYaw'],i) for i,p in photos.items())
gaps=[[i,j,round((b-a)%360,1)] for (a,i),(b,j) in zip(ordered,ordered[1:]+ordered[:1])]
materials={}
for f in sorted((root/'figure08'/'交付').glob('*.glb')):
    b=f.read_bytes();data=json.loads(b[20:20+int.from_bytes(b[12:16],'little')])
    materials[f.name]=dict(sha256=hashlib.sha256(b).hexdigest(),extensions=data.get('extensionsUsed'),dome=[m for m in data['materials'] if m.get('name') in ['DOME07_ClearGlass','DOME07_GlassInnerWall','DOME07_GlassRolledEdge']])
files=['production06/reports/SHA256SUMS.txt','figure07/交付/SHA256SUMS.txt','figure08/交付/SHA256SUMS.txt']
checks={}
for fname in files:
    base=root/('production06' if fname.startswith('production06') else str(Path(fname).parent))
    lines=(root/fname).read_text('utf-8-sig').splitlines()
    for line in lines:
        digest,path=line.split('  ',1)
        if hashlib.sha256((base/path).read_bytes()).hexdigest()!=digest:raise RuntimeError(path)
    checks[fname]=len(lines)
print(gaps,checks)
(d/'profile.json').write_text(json.dumps(dict(photos=photos,gaps=gaps,materials=materials,unchanged=checks,alternatives=rows,groups=groups),ensure_ascii=False,indent=2),'utf8')
