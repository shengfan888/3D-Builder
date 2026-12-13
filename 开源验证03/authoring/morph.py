"""Run in Blender 4.5.5 with --factory-startup --disable-autoexec -b -P morph.py -- out."""
import bpy, sys, csv, json, struct, math
from pathlib import Path
from mathutils.kdtree import KDTree

out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
out.mkdir(exist_ok=True, parents=True)
weights = [(0.,0.),(1.,0.),(0.,1.),(.5,0.),(0.,.5),(.65,.75),(1.,1.)]
names = ['Lid_L','Lip_R']
rows = []

def mesh_obj(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.shape_key_add(name='Basis')
    return ob

def source(nonlinear):
    # Synthetic 80 x 60 mm curved patch, 9 x 7 control points.
    verts = [((x-4)*.01,(y-3)*.01,-.0004*((x-4)**2+(y-3)**2))
             for y in range(7) for x in range(9)]
    faces = [(k,k+1,k+10,k+9) for k in range(54) if k%9 != 8]
    ob = mesh_obj('Reference', verts, faces)
    for name,cx,cy,dy,dz in zip(names,[2,5],[4,2],[-.008,.004],[.003,.009]):
        k = ob.shape_key_add(name=name, from_mix=False)
        for i,p in enumerate(k.data):
            a = math.exp(-((i%9-cx)**2 + 1.7*(i//9-cy)**2)/1.45)
            p.co.y += dy*a
            p.co.z += dz*a
    sub = ob.modifiers.new('Subdivision','SUBSURF')
    sub.levels = sub.render_levels = 2
    if nonlinear:
        deform = ob.modifiers.new('Deliberate_non_linearity','SIMPLE_DEFORM')
        deform.deform_method = 'TWIST'
        deform.deform_axis = 'Y'
        deform.angle = 1.4
    return ob

def sample(ob,w):
    if ob.data.shape_keys:
        for name,val in zip(names,w):
            ob.data.shape_keys.key_blocks[name].value = val
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return ([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices],
            [tuple(p.vertices) for p in ev.data.polygons])

def max_nearest(a,b):
    tree = KDTree(len(b))
    for i,v in enumerate(b):
        tree.insert(v,i)
    tree.balance()
    return max(tree.find(v)[2] for v in a)

for variant, nonlinear, apply, rebuild in [
        ('ignore_stack',False,False,False),('apply_stack',False,True,False),
        ('rebuild_subdiv',False,False,True),('rebuild_twist',True,False,True)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob = source(nonlinear)
    samples = [sample(ob,w) for w in weights]
    sample(ob,(0,0))
    if rebuild:
        verts,faces = samples[0]
        assert all(len(v)==len(verts) and f==faces for v,f in samples)
        ob = mesh_obj('Evaluation_copy',verts,faces)
        for name,(target,_) in zip(names,samples[1:3]):
            k = ob.shape_key_add(name=name,from_mix=False)
            for p,v in zip(k.data,target):
                p.co = v
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    path = out/(variant+'.glb')
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',
          export_apply=apply,use_selection=True,export_morph=True,export_animations=False)
    raw = path.read_bytes()
    n = struct.unpack_from('<I',raw,12)[0]
    gltf = json.loads(raw[20:20+n])
    prim = gltf['meshes'][0]['primitives'][0]
    ids = gltf['meshes'][0].get('extras',{}).get('targetNames',[])
    nkeys = len(prim.get('targets',[]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    [obj] = [o for o in bpy.context.scene.objects if o.type=='MESH']
    for w,(expect,_) in zip(weights,samples):
        got,_ = sample(obj,w)
        err = 1000*max(max_nearest(expect,got),max_nearest(got,expect))
        rows.append(dict(variant=variant,apply=int(apply),nonlinear=int(nonlinear),
                         lid=w[0],lip=w[1],expected_vertices=len(expect),vertices=len(got),
                         target_count=nkeys,target_names=' '.join(ids),vertex_set_max_mm=round(err,8),
                         pass_probe=int(ids==names and nkeys==2 and len(got)==len(expect) and err<=.01)))
with (out/'morph.csv').open('w',newline='',encoding='utf-8') as fp:
    writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print('BLENDER', bpy.app.version_string,'EXPORTER',gltf['asset']['generator'])
print('MORPH_ROWS',len(rows))
