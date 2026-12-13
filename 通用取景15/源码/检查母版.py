"""Join sanity check of the teaching master before calling the shape experiment complete."""
import numpy as np,csv,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parents[1]
rows=[]
for label in ['源文件','木椅修订']:
    root=H/'原创模型'/label
    g=np.load(root/'seat.npz',allow_pickle=False)
    v,f,names,idx=[g[k] for k in ['v','f','names','idx']]
    for k,name in enumerate(names):
        if not name.startswith('Dowel.') or int(name[-3:]) not in [5,11,13,14,15,16,17,18,19]:continue
        q=v[np.unique(f[idx==k])]
        points=q[q[:,2]>q[:,2].max()-.028]
        r=np.linalg.norm(points[:,:2]+[0,.128],axis=1)
        angle=np.arctan2(points[:,0],points[:,1]+.128)
        base=1.896-.118*(angle/1.162)**2
        radial=((r<.845)|(r>.950));vertical=((points[:,2]<base)|(points[:,2]>base+.349))
        outside=np.sum(radial|vertical|(abs(angle)>1.162))
        rows.append(dict(版本=label,支杆=name,样点=len(points),最小半径=round(r.min(),6),最大半径=round(r.max(),6),超出理想梁体数=outside))
        if label=='木椅修订':assert outside==0,rows[-1]
assert len(rows)==18
with (H/'验证'/'木椅端头.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('9 dowels x 2 versions',sum(x['超出理想梁体数']>0 for x in rows[:9]),sum(x['超出理想梁体数']>0 for x in rows[9:]))
# Confirm v11 inputs and outputs, including a new identity for every isolated run.
ids=set()
for p in [*(H/'原创模型').rglob('seal.json'),*(H/'画面').rglob('seal.json'),*(H/'验证'/'明细').rglob('seal.json')]:
    r=json.loads(p.read_text(encoding='utf8'))
    assert r['appcontainer'] and r['worker'] not in ids
    ids.add(r['worker'])
    for n,sha in r['outputs'].items():
        assert hashlib.sha256((p.parent/n).read_bytes()).hexdigest()==sha
    if p.parent.name in ['mesh','reopen']:
        meta=p.parent.parent
        test=p.parent.name=='reopen'
        refs={'run.py':H.parent/'大件实测11'/'src'/('verify.py' if test else 'guard/produce.py')}
        if test:refs.update({'model.glb':meta/'mesh/model.glb','cameras.json':meta/'cameras.json'})
        else:refs.update({'evidence.npz':meta/'evidence.npz','job.json':meta/'job.json'})
        for f,q in refs.items():assert hashlib.sha256(q.read_bytes()).hexdigest()==r['inputs'][f]
print('distinct workers with matching outputs',len(ids))
