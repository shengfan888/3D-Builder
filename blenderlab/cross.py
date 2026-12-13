"""Independent Blender evaluator across all geometry GLBs. GLB XYZ -> (X, -Z, Y) in Blender."""
import bpy,csv,json,math,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
G=D.parent/'geometry';out=D/'out'
def load_csv(name):
    with (G/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    (out/(name+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf-8')
    print(name,rows)
expected={}
for r in load_csv('probes.csv')+load_csv('followup_probes.csv'):expected.setdefault(r['name'],[]).append(r)
def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=G/'artifacts'/(name+'.glb')
    bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()
    meshes=[x for x in bpy.context.scene.objects if x.type=='MESH']
    if len(meshes)!=1:raise RuntimeError(name)
    return meshes[0],hashlib.sha256(p.read_bytes()).hexdigest()
def measure(o,original):
    bpy.context.view_layer.update()
    obj=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=obj.data
    verts=[(obj.matrix_world@v.co)*1000 for v in mesh.vertices]
    mesh.calc_loop_triangles()
    faces=[list(t.vertices) for t in mesh.loop_triangles]
    if not faces or not verts:raise ValueError('empty')
    b=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    checks=expected[original]
    if len(checks)!=398:raise ValueError('invalid test count')
    errors=disagreements=0
    counts=dict(coarse=0,mid=0,fine=0,rib=0,bore_big=0,bore_small=0)
    for q in checks:
        h=b.ray_cast((float(q['x_mm']),-10.,float(q['y_mm'])),(0.,1.,0.))[0]
        target=q['expected_z_mm']
        ok=(h is None) if target=='clear' else h is not None and abs(-h.y-float(target))<=0.02
        errors+=int(not ok);disagreements+=int(ok!=(q['passed']=='True'))
        counts[q['feature']]+=int(not ok)
    return {'triangles':len(faces),'n':len(checks),'misses':errors,'flips':disagreements,**counts}
rows=[]
for r in load_csv('results.csv')+load_csv('followup.csv'):
    o,sha=load(r['name'])
    if sha!=r['sha256']:raise ValueError('wrong input version')
    rows.append(dict(name=r['name'],source_sha=sha,ref_misses=int(r['misses']),**measure(o,r['name'])))
write('geometry_cross',rows)
o,sha=load('reference')
rows=[]
for mode,params in [('COLLAPSE',[.9,.6,.4,.25,182/1110,.12,.07]),('DISSOLVE',[.1,1,3,7,12,25,50])]:
    for p in params:
        mod=o.modifiers.new('test','DECIMATE')
        mod.decimate_type=mode
        if mode=='COLLAPSE':mod.ratio=p
        else:mod.angle_limit=math.radians(p)
        res=measure(o,'reference')
        rows.append(dict(mode=mode,param=p,**res))
        o.modifiers.remove(mod)
write('blender_decimation',rows)
