"""Synthetic millimetre fixtures. No assets from previous experiments needed."""
from pathlib import Path
import sys,csv
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root/'.deps'),str(root.parents[1]/'geometry/.deps')]
import numpy as np
import igl, manifold3d as mf, trimesh as tm

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)

def write(name,rows):
    with (out/name).open('w',newline='',encoding='utf-8') as fp:
        writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(name,len(rows))

def grid(nx,ny):
    pts = np.array([(x,y,0) for y in range(ny) for x in range(nx)],float)
    faces = []
    for y in range(ny-1):
        for x in range(nx-1):
            k = nx*y+x
            faces.extend([[k,k+1,k+nx],[k+1,k+nx+1,k+nx]])
    return pts,np.array(faces,np.int64)

def controls():
    pts,faces = grid(25,19)
    x,y,z = pts.T.copy()
    boundary = (x==0)|(x==24)|(y==0)|(y==18)
    protected = (x>=12)&(x<=14)&(y>=8)&(y<=10)
    handles = (x==9)&(y==9)
    pts[:,0] = (x-12)*2.5
    pts[:,1] = (y-9)*2.5
    pts[:,2] = -(.04*(x-12)**2+.06*(y-9)**2)
    edges = np.unique(np.sort(np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1),axis=0)
    def lengths(v):
        return np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
    def normals(v):
        p = v[faces]
        return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    rows = []
    for scale in (.5,1.,2.):
        aim = pts.copy()
        aim[handles] += scale*np.array([1.2,1.8,4.])
        for mode in ('move_single','arap_border','arap_protect'):
            if mode=='move_single':
                result = aim
            else:
                pins = boundary|handles
                if mode=='arap_protect':
                    pins |= protected
                b = np.where(pins)[0].astype('i4')
                data = igl.ARAPData()
                data.max_iter = 20
                igl.arap_precomputation(pts,faces,3,b,data)
                result = igl.arap_solve(aim[b],data,pts.copy())
            assert np.isfinite(result).all()
            stretch = np.abs(lengths(result)/lengths(pts)-1)
            opposite = np.sum(normals(result)*normals(pts),axis=1)<=0
            rows.append(dict(mode=mode,scale=scale,vertices=len(pts),triangles=len(faces),
                aim_error_mm=round(float(np.linalg.norm(result[handles]-aim[handles])),9),
                protected_max_mm=round(float(np.linalg.norm(result[protected]-pts[protected],axis=1).max()),8),
                max_len_change_pct=round(float(100*stretch.max()),6),
                p95_len_change_pct=round(float(100*np.percentile(stretch,95)),6),
                opposing_normals=int(opposite.sum())))
    write('arap.csv',rows)

def paired_holes():
    # A planar open plate with two identical missing cells. Left is intended, right is damage.
    pts,full = grid(11,7)
    centers = pts[full].mean(axis=1)
    missing = (np.floor(centers[:,1])==2)&np.isin(np.floor(centers[:,0]),[2,7])
    rows = []
    for seed in range(5):
        rng = np.random.default_rng(seed)
        inv = rng.permutation(len(pts))
        vertices = pts[np.argsort(inv)]
        faces = rng.permutation(inv[full[~missing]])
        def classify(f):
            result = {}
            for loop in igl.boundary_loop_all(f):
                if len(loop)==32:
                    result['outer'] = set(loop)
                else:
                    assert len(loop)==4
                    cx,cy,_ = vertices[loop].mean(axis=0)
                    assert cy==2.5 and cx in (2.5,7.5)
                    result['intent' if cx==2.5 else 'damage'] = set(loop)
            return result
        ids = classify(faces)
        mesh = tm.Trimesh(vertices=vertices,faces=faces,process=False)
        receipt = bool(tm.repair.fill_holes(mesh))
        assert np.array_equal(mesh.vertices,vertices) and np.array_equal(mesh.faces[:len(faces)],faces)
        added = np.array(mesh.faces[len(faces):])
        assert len(added)==4
        selected = [f for f in added if set(f)<=ids['damage']]
        assert len(selected)==2
        for mode,candidate in [('input',faces),('fill_all',np.array(mesh.faces)),
                               ('select_patch',np.vstack([faces,selected]))]:
            rings = classify(candidate)
            rows.append(dict(seed=seed,mode=mode,faces=len(candidate),loops=len(rings),
                outer=int('outer' in rings),keep_open=int('intent' in rings),
                damage_open=int('damage' in rings),
                fill_all_receipt=int(receipt) if mode=='fill_all' else '',
                pass_probe=int(set(rings)=={'outer','intent'})))
    write('repair.csv',rows)

def provenance():
    plate = mf.Manifold.cube([60,40,3],True).as_original()
    bore = mf.Manifold.cylinder(5,3,3,16,True).as_original()
    shape = plate-bore
    rows = []
    for name,ob in [('cut',shape),('simplify',shape.simplify(.05)),('reset',shape.as_original())]:
        mesh = ob.to_mesh()
        runs = np.asarray(mesh.run_index)//3
        assert runs[-1]==len(mesh.tri_verts)
        p = mesh.vert_properties[mesh.tri_verts,:3]
        # Independent geometric classification of this cylindrical bore wall.
        expected = np.all(np.isclose(np.linalg.norm(p[:,:,:2],axis=2),3),axis=1)
        origins = np.repeat(mesh.run_original_id,np.diff(runs).astype(int))
        wall = origins==bore.original_id()
        base = origins==plate.original_id()
        rows.append(dict(mode=name,triangles=len(p),runs=len(runs)-1,volume_mm3=round(ob.volume(),8),
                         wall_by_geometry=int(expected.sum()),wall_by_history=int(wall.sum()),
                         plate_by_history=int(base.sum()),unassigned=int((~(wall|base)).sum()),
                         wall_mismatches=int((wall!=expected).sum())))
    write('boolean.csv',rows)

controls()
paired_holes()
provenance()
