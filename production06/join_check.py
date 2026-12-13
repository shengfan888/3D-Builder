"""Additional geometric observation on the sealed GLB. Independent of the handle opening test."""
import bpy, json
from mathutils import Vector
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
p=Path(__file__).resolve().parent
bpy.ops.import_scene.gltf(filepath=str(p/'cup.glb'))
body=bpy.data.objects['Vessel']
handle=bpy.data.objects['Handle']
points=[handle.matrix_world @ v.co for v in handle.data.vertices]
points.extend(handle.matrix_world @ q.center for q in handle.data.polygons)
inv=body.matrix_world.inverted()
normal=inv.to_3x3()@Vector((1,0,0))
margins=[]
joins=[0,0]
for q in points:
    start=Vector((0,q.y,q.z))
    hit,where,_,_=body.ray_cast(inv@start,normal)
    if not hit:
        raise ValueError('missing interior wall')
    cavity=(body.matrix_world@where).x
    margins.append((q.x-cavity)*1000)
    if q.x<.05:
        hit,where,_,_=body.ray_cast(inv@Vector((.10,q.y,q.z)),-normal)
        if not hit:raise ValueError('missing exterior wall')
        if q.x < (body.matrix_world @ where).x and q.x>cavity:joins[int(q.z>.05)]+=1
out=dict(sample_count=len(points),inside_count=sum(x<=0 for x in margins),min_clearance_mm=min(margins),
         bottom_top_in_wall=joins,passed=min(margins)>.1 and min(joins)>0)
Path('joint.json').write_text(json.dumps(out,indent=2),encoding='utf8')
