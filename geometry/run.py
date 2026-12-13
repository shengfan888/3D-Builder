"""Process-local, millimeter-space tests of geometry, simplification and GLB roundtrip."""
import csv
import hashlib
import importlib.metadata
import json
import math
import os
import platform
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.deps'))
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','TBB_NUM_THREADS'):
    os.environ[key] = '1'
import fast_simplification as fs
import manifold3d
import numpy as np
import trimesh as tm

M = manifold3d.Manifold
OUT = ROOT / 'artifacts'
OUT.mkdir(exist_ok=True)
# All distances in millimeters until GLB output. +Z faces camera.
GROOVES = ((4.,2.,.80),(0.,.70,.30),(-4.,.24,.10)) # (center y, width, depth)
BORES = ((-20.,9.,1.),(20.,9.,.30)) # (x,y,radius)

def shape(segments=128, omit_fine=False, omit_small_hole=False):
    part = M.cube((60,36,4), center=True)
    for x,y,r in BORES:
        if omit_small_hole and x>0:
            continue
        part -= M.cylinder(6, r, quality=segments, center=True).translate((x,y,0))
    for y,w,d in GROOVES:
        if omit_fine and y<0:
            continue
        part -= M.cube((36,w,2*d),center=True).translate((0,y,2))
    # Rib projects 0.90 mm above the plate.
    part += M.cube((26,.28,1), center=True).translate((0,-10,2.4))
    return part

def tri(part):
    m=part.to_mesh64()
    return tm.Trimesh(np.array(m.vert_properties[:,:3]),np.array(m.tri_verts),process=False)

def emit(name,mesh):
    path=OUT/(name+'.glb')
    glb=tm.Trimesh(np.array(mesh.vertices)/1000,np.array(mesh.faces),process=False)
    glb.export(path)
    read=tm.load_mesh(path,process=False)
    return tm.Trimesh(np.array(read.vertices)*1000,np.array(read.faces),process=False)

def probes():
    # Independent design measurements, no generated face, vertex or node ids needed.
    out=[]
    for label,y,w,depth,half in (
        ('coarse',4.,2.,.80,18.), ('mid',0.,.70,.30,18.),
        ('fine',-4.,.24,.10,18.), ('rib',-10.,.28,-.90,13.)):
        for x in np.linspace(-.96*half,.96*half,7):
            for fraction in (-.56,-.44,0,.44,.56):
                out.append((label,x,y+fraction*w,2-depth if abs(fraction)<.5 else 2.))
    for label,x,y,r in (('bore_big',-20.,9.,1.),('bore_small',20.,9.,.30)):
        out.append((label,x,y,None))
        for a in np.linspace(0,2*math.pi,64,endpoint=False):
            for s in (.95,1.05):
                out.append((label,x+s*r*math.cos(a),y+s*r*math.sin(a),None if s<1 else 2.))
    return out

def height(mesh,xy):
    # Vertical ray from z=+infinity along -Z. Independent barycentric intersection.
    # A vertical face has zero XY area so the test points are offset from edges.
    a,b,c=np.transpose(mesh.triangles,(1,0,2))
    u=b-a
    v=c-a
    det=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    ok=np.abs(det)>1e-14
    a,u,v,det=a[ok],u[ok],v[ok],det[ok]
    if not len(det):
        raise ValueError('No projected triangles')
    ans=[]
    for pts in np.array_split(np.atleast_2d(xy),max(1,math.ceil(len(xy)/64))):
        d=pts[:,None,:]-a[None,:,:2]
        s=(d[:,:,0]*v[:,1]-d[:,:,1]*v[:,0])/det
        t=(d[:,:,1]*u[:,0]-d[:,:,0]*u[:,1])/det
        inside=(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
        z=a[:,2]+s*u[:,2]+t*v[:,2]
        ans.extend(np.where(inside,z,-np.inf).max(axis=1))
    return np.array(ans)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def measure(name,mesh,base):
    if mesh.is_empty or not np.isfinite(mesh.vertices).all():
        raise ValueError('invalid mesh')
    tests=probes()
    assert len(tests)==398
    obs=height(mesh,np.asarray([(x,y) for _,x,y,_ in tests]))
    misses={}
    errors=[]
    for (feature,x,y,expected),actual in zip(tests,obs,strict=True):
        if np.isnan(actual):
            raise ValueError("NaN")
        passed=bool(np.isneginf(actual) if expected is None else abs(actual-expected)<=.02)
        misses[feature]=misses.get(feature,0)+int(not passed)
        errors.append([name,feature,round(x,6),round(y,6),expected if expected is not None else 'clear',
                       round(actual,7) if np.isfinite(actual) else 'clear',passed])
    vol=100*abs(mesh.volume/base.volume-1.)
    ext=100*np.max(np.abs(mesh.extents/base.extents-1.))
    broad=bool(mesh.is_watertight and mesh.is_winding_consistent and vol<=1 and ext<=1)
    ok=bool(broad and int(mesh.euler_number)==-2 and sum(misses.values())==0)
    result={
        'faces':len(mesh.faces),'watertight':bool(mesh.is_watertight),
        'consistent':bool(mesh.is_winding_consistent),'euler':int(mesh.euler_number),
        'volume_mm3':round(float(mesh.volume),6), 'delta_volume_pct':round(float(vol),6),
        'max_delta_extent_pct':round(float(ext),6),'global_pass':broad,
        'misses':sum(misses.values()),**{k+'_misses':v for k,v in misses.items()},'combined_pass':ok}
    return result,errors

def decimate(m,n,agg=7,scale=1.,border=False):
    v,f=fs.simplify(np.array(m.vertices)*scale,np.array(m.faces,dtype=np.int32),
                    target_count=int(n),agg=agg,preserve_border=border)
    return tm.Trimesh(v/scale,f,process=False)

def designs():
    base_part=shape()
    base=tri(base_part)
    yield 'reference','control','all features',base
    yield 'omit_fine','control','omit 0.24x0.10 groove',tri(shape(omit_fine=True))
    yield 'omit_bore','control','omit r=0.30 bore',tri(shape(omit_small_hole=True))
    for segments in (4,8,12,16,24,32,64):
        built=tri(shape(segments))
        target=len(built.faces)
        yield f'source_{segments}','source',f'segments={segments}',built
        yield f'budget_{segments}','decimate_to_source',f'target_count={target};agg=7',decimate(base,target)
    for tol in (.005,.025,.05,.1,.2,.4,.8,1.6):
        yield 'tolerance_'+str(tol).replace('.','p'),'manifold_simplify',f'tolerance_mm={tol}',tri(base_part.simplify(tol))
    for goal in (500,200,120,80,52):
        for agg in (3,7,10):
            for unit,scale in (('mm',1.),('m',.001)):
                yield f'qem_{goal}_{agg}_{unit}','fast_simplification',f'target_count={goal};agg={agg};unit={unit}',decimate(base,goal,agg=agg,scale=scale)
    yield 'border_80','border_on','target_count=80;agg=7;preserve_border=True',decimate(base,80,border=True)

def write_table(file,rows):
    with (ROOT/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def repair_tests():
    # One input geometry can denote a damaged block or a deliberately open shell.
    box=tm.creation.box(extents=[30.,20.,10.])
    box.update_faces(box.face_normals[:,2]<.5)
    rows=[]
    for fix in (False,True):
        candidate=box.copy()
        if fix: candidate.fill_holes()
        name='box_repaired' if fix else 'box_open'
        mesh=emit(name,candidate)
        z=height(mesh,np.array([[0.,0.],[7.,3.],[-5.,-6.]]))
        row=dict(name=name,fill_holes=fix,faces=len(mesh.faces),watertight=bool(mesh.is_watertight),
                 z_mm=round(float(z[0]),5),solid_task_pass=bool(mesh.is_watertight and np.allclose(z,5,atol=.001)),
                 open_top_task_pass=bool(not mesh.is_watertight and np.allclose(z,-5,atol=.001)),sha256=digest(OUT/(name+'.glb')))
        rows.append(row)
        print(json.dumps(row))
    assert rows[0]['open_top_task_pass'] and rows[1]['solid_task_pass']
    write_table('repair.csv',rows)

def main():
    env=dict(python=sys.version,platform=platform.platform(),packages={
        s:importlib.metadata.version(s) for s in ['numpy','trimesh','manifold3d','fast-simplification','networkx']},
        script_sha256=digest(Path(__file__)),units='GLB=m, analysis=mm',probes=len(probes()))
    print(json.dumps(env,indent=2))
    (ROOT/'environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
    rows=[]
    base=tri(shape())
    with (ROOT/'probes.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['name','feature','x_mm','y_mm','expected_z_mm','readback_z_mm','passed'])
        last=perf_counter()
        for name,method,params,candidate in designs():
            pre,pre_table=measure(name,candidate,base)
            path=OUT/(name+'.glb')
            saved=emit(name,candidate)
            post,post_table=measure(name,saved,base)
            w.writerows(post_table)
            changes=sum(p[-1]!=q[-1] for p,q in zip(pre_table,post_table,strict=True))
            row=dict(name=name,method=method,params=params,**post,source_faces=pre['faces'],
                source_misses=pre['misses'],source_pass=pre['combined_pass'],probe_flips=changes,
                bytes=path.stat().st_size,sha256=digest(path),elapsed_ms=round((perf_counter()-last)*1000,3))
            print(json.dumps(row),flush=True)
            rows.append(row)
            last=perf_counter()
    assert rows[0]['combined_pass'] and not rows[1]['combined_pass'] and not rows[2]['combined_pass']
    assert len(rows)==56 and len(set(x['name'] for x in rows))==len(rows)
    write_table('results.csv',rows)
    repair_tests()
    print('DONE',len(rows),'plate runs + 2 shell variants.')

if __name__=='__main__':
    main()
