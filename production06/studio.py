"""Independent Blender read-back on a fresh copy. Never run on the host."""
import bpy, sys, math, traceback, json
from mathutils import Vector
from pathlib import Path

W=Path.cwd()
I=Path(__file__).resolve().parent
def check(x,what):
    if not x:raise ValueError(what)
def bounds(ob):
    pts=[ob.matrix_world @ v.co for v in ob.data.vertices]
    return [min(p[i] for p in pts) for i in range(3)]+[max(p[i] for p in pts) for i in range(3)]
def meshes():
    return {ob.name:ob for ob in bpy.context.scene.objects if ob.type=='MESH'}
def summary(parts):
    ans={}
    for name,obj in parts.items():
        m=obj.data
        m.calc_loop_triangles()
        ans[name]=[bounds(obj),len(m.loop_triangles)]
    return ans
def inspect():
    # Source opened only after an independent, empty factory restart.
    bpy.ops.wm.open_mainfile(filepath=str(I/'cup.blend'),load_ui=False,use_scripts=False)
    obj=meshes()
    check(set(obj)=={'Vessel','Handle'} and len(bpy.context.scene.objects)==2,'unexpected parts')
    check(not bpy.data.libraries and not bpy.data.texts and not bpy.data.actions and not bpy.data.filepath.endswith('.py'),'unexpected source content')
    check(not bpy.utils.blend_paths(absolute=True,packed=False,local=False),'external references')
    check(all(not ob.modifiers and not ob.animation_data and not ob.constraints and not ob.hide_render for ob in obj.values()),'expected static meshes')
    src=summary(obj)
    # Rebuild the delivery from its GLB in an empty file. No user-supplied lights, scene or scripts.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(I/'cup.glb'))
    obj=meshes()
    check(set(obj)==set(src),'lost names')
    got=summary(obj)
    match=all(got[n][1]==src[n][1] and all(abs(x-y)<.00002 for x,y in zip(got[n][0],src[n][0])) for n in src)
    v=obj['Vessel']
    h=obj['Handle']
    check(all(not o.modifiers for o in obj.values()),'unsupported modifiers')
    def ray(ob,pt,direction):
        inv=ob.matrix_world.inverted()
        hit,where,normal,idx=ob.ray_cast(inv@Vector(pt),(inv.to_3x3()@Vector(direction)).normalized())
        if hit:return ob.matrix_world@where
    def transparent(x,z):
        return all(ray(ob,(x,-.25,z),(0,1,0)) is None for ob in (v,h))
    opening=all(transparent(x,z) for x in [.052,.059,.063] for z in [.045,.052,.060])
    opening=opening and not transparent(.071,.052) and h.bound_box is not None
    center=ray(v,(0,0,.19),(0,0,-1))
    wall=ray(v,(0,0,.072),(1,0,0))
    low=ray(v,(0,0,-.01),(0,0,1))
    hollow=(center is not None and low is not None and wall is not None and .006<center.z<.016 and
            low.z<center.z-.002 and .035<wall.x<.045)
    mats=[m for m in v.data.materials if m and m.name.startswith('Celadon')]
    check(len(mats)==1,'missing glaze')
    bs=next(n for n in mats[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    matte=bs.inputs['Roughness'].default_value>=.48 and bs.inputs['Metallic'].default_value<.05
    check(any(slot.material==mats[0] for slot in h.material_slots),'missing handle material')
    result=dict(editable=True,parts=True,glb_matches=match,height_mm=round((got['Vessel'][0][5]-got['Vessel'][0][2])*1000,3),
                foot_mm=round(got['Vessel'][0][2]*1000,3),matte=matte,handle_open=opening,hollow=hollow,
                triangles=sum(q[1] for q in got.values()),offline=True)
    (W/'measured.json').write_text(json.dumps(dict(read=result,source=src,delivered=got,version=bpy.app.version_string),indent=2),'utf8')
    return result
def render():
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=36
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.025
    scene.cycles.max_bounces=6
    scene.render.resolution_x=scene.render.resolution_y=1024
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.filepath=str(W/'product.png')
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=0
    world=bpy.data.worlds.new('Daylight')
    scene.world=world
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.72,.79,.88,1)
    bg.inputs['Strength'].default_value=.43
    bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.00003))
    base=bpy.context.object
    paper=bpy.data.materials.new('Warm limestone')
    paper.use_nodes=True
    n=paper.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(.60,.54,.45,1)
    n.inputs['Roughness'].default_value=.92
    base.data.materials.append(paper)
    target=Vector((.011,.003,.046))
    def aim(o):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    def light(name,xyz,power,size,color,depth):
        data=bpy.data.lights.new(name,'AREA')
        data.energy=power
        data.shape='RECTANGLE'
        data.size=size
        data.size_y=depth
        data.color=color
        obj=bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location=xyz
        aim(obj)
    light('Window',(-.225,-.21,.32),3.45,.20,(1,.92,.82),.30)
    light('Edge',(.08,.22,.27),2.75,.25,(1,.925,.80),.113)
    light('Card',(.245,-.085,.11),.50,.125,(.72,.89,1),.24)
    bpy.ops.object.camera_add(location=(.135,-.405,.229))
    cam=bpy.context.object
    aim(cam)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=.166
    cam.data.clip_start=.005
    scene.camera=cam
    bpy.ops.render.render(write_still=True)
try:
    res=inspect()
    render()
    (W/'done.txt').write_text('completed','utf8')
except BaseException:
    (W/'diagnostics.txt').write_text(traceback.format_exc()[:10000],'utf8')
    raise
