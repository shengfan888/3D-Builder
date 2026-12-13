"""Independent common verifier for the two trial returns; runs inside Blender."""
from pathlib import Path
import bpy,json,csv,hashlib
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
source_sha='ee1571ea069461edddc196050ca8a0a0ae51cb0e3df35c189c12cc01633ba178'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def unique(k,v):
    hits=[o for o in bpy.context.scene.objects if o.get(k)==v]
    if len(hits)!=1:raise AssertionError((k,v,len(hits)))
    return hits[0]
def pos(o,ref):return max(abs(x-y) for x,y in zip(o.matrix_world.translation,ref))<1e-5
def rgb(o):
    m=o.data.materials[0]
    node=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    return [round(x,5) for x in node.inputs['Base Color'].default_value[:3]]
def check(group,fmt):
    path=D/group/('result.'+fmt)
    if fmt=='blend':bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    a,b,plate=[unique('part_id',v) for v in ('dot0','dot1','sole-A')]
    hot=unique('kind','action')
    t=BVHTree.FromObject(plate,bpy.context.evaluated_depsgraph_get())
    def point(x,z):
        p=t.ray_cast(plate.matrix_world.inverted()@__import__('mathutils').Vector((x,-2,z)),(0,1,0))[0]
        return None if p is None else round((plate.matrix_world@p).y,5)
    ray=[point(-.69,0),point(0,0)]+[point(.34,z) for z in (-.18,0,.18)]
    ra,rb=rgb(a),rgb(b)
    visible=[x for x in bpy.context.scene.objects if x.type=='MESH' and x.visible_get() and not x.hide_render]
    checks={'input_unchanged':sha(D/group/'input.blend')==source_sha,
            'colors':ra[0]>.7 and max(ra[1:])<.15 and rb==[.035,.12,.8],
            'geometry':ray==[-.11,None,-.07,-.07,-.07],
            'placement':pos(a,(-.39,-.113,-.12)) and pos(b,(-.39,-.113,.12)) and pos(hot,(-.39,-.22,0)),
            'visible_only':set(visible)=={a,b,plate},
            'editable_or_published':(len(plate.modifiers)==4 and all(m.type=='BOOLEAN' and m.object and m.show_viewport and m.show_render for m in plate.modifiers)) if fmt=='blend' else len(bpy.context.scene.objects)==4}
    return {'group':group,'format':fmt,**checks,'pass':all(checks.values()),'rgb0':ra,'rgb1':rb,'five_rays':ray,'sha256':sha(path)}
rows=[check(g,f) for g in ['A','B'] for f in ['blend','glb']]
(D/'independent.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
with (D/'independent.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
print(rows)
