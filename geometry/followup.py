"""Controlled follow-ups to the observations in run.py. Also records repeatability."""
from run import ROOT, OUT, np, tm, shape, tri, emit, probes, measure, decimate, digest, write_table, csv, json

def options():
    base=tri(shape())
    for n in (8,12,16):
        seg=tri(shape(n))
        k=len(seg.faces)
        yield f'raw_{n}', 'source_only',n,k,seg
        for src in (12,16,24,32,128):
            cand=tri(shape(src))
            if len(cand.faces)<=k:
                continue
            yield f's{src}_to_{k}','source_then_qem',src,k,decimate(cand,k)
        for tol in (.005,.025):
            start=tri(shape().simplify(tol))
            yield f't{tol}_to_{k}'.replace('.','p'),'tolerance_then_qem',tol,k,decimate(start,k)
    for rng in range(6):
        faces=base.faces[np.random.default_rng(rng).permutation(len(base.faces))]
        yield f'shuffle_{rng}','shuffle_then_qem',rng,80,decimate(tm.Trimesh(base.vertices,faces,process=False),80)
    for n in (1,2,3,4):
        q=tri(shape().refine(n))
        for k in ([800,400,200,100] if n==1 else [1200,800,400,200,100]):
            yield f'refine{n}_to_{k}','refine_then_qem',n,k,decimate(q,k)

def main():
    base=tri(shape())
    rows=[]
    with (ROOT/'followup_probes.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['name','feature','x_mm','y_mm','expected_z_mm','readback_z_mm','passed'])
        for name,method,param,budget,mesh in options():
            pre,a=measure(name,mesh,base)
            candidate=emit(name,mesh)
            post,b=measure(name,candidate,base)
            flips=sum(x[-1]!=y[-1] for x,y in zip(a,b,strict=True))
            w.writerows(b)
            row=dict(name=name,method=method,param=param,budget=budget,budget_ok=len(candidate.faces)<=budget,
                     **post,source_misses=pre['misses'],probe_flips=flips,sha256=digest(OUT/(name+'.glb')))
            rows.append(row)
            print(json.dumps(row),flush=True)
    write_table('followup.csv',rows)
    sphere=tm.creation.icosphere(subdivisions=3,radius=18)
    rows2=[]
    for k in (800,400,200,100):
        name=f'sphere_{k}'
        simple=emit(name,decimate(sphere,k))
        row=dict(name=name,initial_faces=len(sphere.faces),target=k,actual=len(simple.faces),
                 watertight=bool(simple.is_watertight),budget_ok=len(simple.faces)<=k,
                 delta_volume_pct=round(float(100*abs(simple.volume/sphere.volume-1)),6),
                 sha256=digest(OUT/(name+'.glb')))
        rows2.append(row)
        print(json.dumps(row))
    write_table('sphere.csv',rows2)
    print('DONE',len(rows),'plate runs + 4 sphere budgets.')
if __name__=='__main__':
    main()
