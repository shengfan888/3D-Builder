"""Blender background tests. Coordinates are Z-up here and Y-up after glTF export."""
from pathlib import Path
import bpy, math, sys, json, csv
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from itertools import product
D=Path(__file__).resolve().parent
OUT=D/'out'
OUT.mkdir(exist_ok=True)
PHASE=sys.argv[sys.argv.index('--')+1]
def report(name,data):
    (OUT/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    if isinstance(data,list) and data:
        with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0].keys())
            w.writeheader()
            w.writerows(data)
    print('RESULT',name, json.dumps(data,ensure_ascii=False),flush=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def active():
    return bpy.context.object
def cube(name,loc,dim):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o=active();o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o
def mat(name,rgba):
    m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgba
    return m
def cut(base,o):
    m=base.modifiers.new('CUT_'+o.name,'BOOLEAN')
    m.operation='DIFFERENCE';m.object=o;m.solver='EXACT'
    o.display_type='WIRE';o.hide_render=True;o.hide_set(True)
def setup():
    reset()
    sole=cube('Sole',(0,0,0),(1.6,0.22,1.1))
    sole['part_id']='sole-A'
    sole.data.materials.append(mat('Ochre',(0.88,0.40,0.05,1)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=0.099,depth=0.5,rotation=(math.pi/2,0,0))
    c=active();c.name='Hole'
    cut(sole,c)
    for i,z in enumerate((-0.18,0,0.18)):
        cut(sole,cube('Groove'+str(i),(0.415,-0.13,z),(0.43,0.12,0.06)))
    blue=mat('Blue',(0.035,0.12,0.80,1))
    for i,z in enumerate((-0.12,0.12)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=0.075,location=(-0.39,-0.113,z))
        dot=active();dot.name='TwinDot_'+('L' if i==0 else 'R')
        dot.data.materials.append(blue)
        dot['part_id']='dot'+str(i)
    bpy.ops.object.empty_add(type='PLAIN_AXES',location=(-0.39,-0.22,0))
    hot=active();hot.name='Hotspot';hot['kind']='action'
    mat('Unused_no_keep',(1,0,0,1))
    mat('Unused_keep',(0,1,0,1)).use_fake_user=True
    bpy.ops.object.select_all(action='DESELECT')
    sole.select_set(True);bpy.context.view_layer.objects.active=sole
    bpy.context.view_layer.update()
def get(n):return bpy.data.objects.get(n)
def tree(objs,evaluated=True):
    dg=bpy.context.evaluated_depsgraph_get()
    v=[];f=[]
    for base in objs:
        o=base.evaluated_get(dg) if evaluated else base
        if o.type!='MESH': continue
        me=o.data;k=len(v)
        v.extend([o.matrix_world@p.co for p in me.vertices])
        f.extend([[k+i for i in p.vertices] for p in me.polygons])
    if not f:raise RuntimeError('No measurable geometry')
    return BVHTree.FromPolygons(v,f),len(f)
def probe(tag,ev=True):
    o=get('Sole')
    if o is None: raise RuntimeError('Sole missing')
    t,n=tree([o],ev)
    def y(x,z):
        p=t.ray_cast((x,-2,z),(0,1,0))[0]
        return None if p is None else round(p[1],6)
    ds=[y(0.34,z) for z in (-0.18,0,0.18)]
    g=sum(d is not None and abs(d+.07)<1e-5 for d in ds)
    solid=y(-.69,0)
    goodbase=solid is not None and abs(solid+.11)<1e-5
    hole=goodbase and y(0,0) is None
    dots=sum(get('TwinDot_'+x) is not None for x in ('L','R'))
    h=get('Hotspot') is not None
    extra=o.get('part_id','')=='sole-A'
    return dict(tag=tag,polygons=n,border_y=solid,central_open=hole,grooves=g,groove_y=ds,dots=dots,hotspot=h,extras=extra,modifiers=len(o.modifiers),accepted=bool(hole and g==3 and dots==2 and h and extra))
def state():
    return dict(unused='Unused_no_keep' in bpy.data.materials,fake_user='Unused_keep' in bpy.data.materials,modifiers=len(get('Sole').modifiers))
def make():
    setup()
    report('before_save',dict(version=bpy.app.version_string,raw_mesh=probe('raw',False),evaluated=probe('evaluated'),saved_state=state()))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'source.blend'),compress=True)
def reopen():
    report('reopened',dict(probe=probe('reopened'),saved_state=state()))
    jobs=[]
    for apply,selected,extras in product([False,True],repeat=3):
        tag={(False,False,True):'full',(True,False,True):'applied',(True,True,True):'selected'}.get((apply,selected,extras),'apply%d_sel%d_props%d'%(apply,selected,extras))
        config=dict(export_apply=apply,use_selection=selected,export_extras=extras)
        # Hidden cutters are helpers, not asset nodes.
        ret=bpy.ops.export_scene.gltf(filepath=str(OUT/(tag+'.glb')),export_format='GLB',use_visible=True,export_yup=True,**config)
        jobs.append(dict(tag=tag,**config,return_code=sorted(ret),n_bytes=(OUT/(tag+'.glb')).stat().st_size))
    report('export_jobs',jobs)
def roundtrips():
    rows=[]
    for job in json.loads((OUT/'export_jobs.json').read_text()):
        reset()
        tag=job['tag']
        bpy.ops.import_scene.gltf(filepath=str(OUT/(tag+'.glb')))
        bpy.context.view_layer.update()
        rows.append({**job,**probe(tag)})
    report('roundtrip',rows)
def controls():
    rows=[]
    for isolate in (False,True):
        a,b=get('TwinDot_L'),get('TwinDot_R')
        shared=a.data.materials[0]
        old=tuple(b.data.materials[0].diffuse_color)
        if isolate:a.data.materials[0]=shared.copy()
        a.data.materials[0].diffuse_color=(.9,.1,.1,1)
        done=a.data.materials[0].diffuse_color[0]>.8
        kept=tuple(b.data.materials[0].diffuse_color)==old
        rows.append(dict(case='isolated' if isolate else 'shared',target=done,protected=kept,observed=b.data.materials[0].diffuse_color[0],ok=done and kept))
        a.data.materials[0]=shared;shared.diffuse_color=old
    for mode in ('relative_retry','set_absolute','check_before_retry'):
        x=a.location.x;goal=x+.05
        for attempt in range(2):
            if mode=='set_absolute':a.location.x=goal
            elif mode=='relative_retry' or abs(a.location.x-goal)>1e-6:a.location.x+=.05
        done=abs(a.location.x-goal)<1e-6
        rows.append(dict(case=mode,target=done,protected=True,observed=round(a.location.x-x,6),ok=done))
        a.location.x=x
    for mode in ('selection_wrong','explicit_id'):
        bpy.ops.object.select_all(action='DESELECT')
        b.select_set(True);bpy.context.view_layer.objects.active=b
        ax,bx=a.location.x,b.location.x
        if mode=='selection_wrong':ret=bpy.ops.transform.translate(value=(.05,0,0))
        else:
            t=[ob for ob in bpy.data.objects if ob.get('part_id')=='dot0']
            if len(t)!=1:raise ValueError('ID did not resolve')
            t[0].location.x=ax+.05;ret={'direct'}
        bpy.context.view_layer.update()
        done=abs(a.location.x-ax-.05)<1e-6
        kept=abs(b.location.x-bx)<1e-6
        rows.append(dict(case=mode,target=done,protected=kept,observed=str(sorted(ret)),ok=done and kept))
        a.location.x=ax;b.location.x=bx
    report('controls',rows)
{'make':make,'reopen':reopen,'roundtrips':roundtrips,'controls':controls}[PHASE]()
