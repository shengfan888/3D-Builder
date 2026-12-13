"""Blender-only script. Executed exclusively from the read-only input directory of a fresh Box."""
import bpy,math,json,sys,traceback
from mathutils import Vector as V
from pathlib import Path
import numpy as np
I=Path(__file__).resolve().parent
W=Path.cwd()
cfg=json.loads((I/'params.json').read_text('utf-8-sig'))
G={
 'plinth':((0,0,0),1,0),
 'regalia':((0,0,0),1,0),
 'hero':((0,0,0),1,0),
 'blue':((-194,-64,0),1.00,-.045),
 'dome':((219,-52,0),1.01,0.035),
}
def bounds(root):
    dg=bpy.context.evaluated_depsgraph_get()
    lo=np.full(3,1e8); hi=-lo.copy(); tris=objs=verts=0
    for obj in root.children_recursive:
        ev=obj.evaluated_get(dg)
        if obj.type not in ('MESH','CURVE','FONT','SURFACE'): continue
        m=ev.to_mesh()
        if len(m.vertices):
            buf=np.empty(len(m.vertices)*3,dtype=np.float32)
            m.vertices.foreach_get("co",buf)
            mat=np.asarray(ev.matrix_world)
            v=buf.reshape(-1,3) @ mat[:3,:3].T+mat[:3,3]
            lo=np.minimum(lo,v.min(axis=0))
            hi=np.maximum(hi,v.max(axis=0))
            tris+=len(m.loop_triangles);verts+=len(v);objs+=1
        ev.to_mesh_clear()
    if not objs or not np.all(np.isfinite([lo,hi])):raise RuntimeError('empty or invalid group '+root.name)
    return dict(min=lo.round(6).tolist(),max=hi.round(6).tolist(),objects=objs,vertices=verts,triangles=tris)
def assemble():
    for key in cfg['parts']:
        path=I/(key+'.py')
        before=set(bpy.data.objects)
        exec(compile(path.read_bytes(),str(path),'exec'),dict(__name__='__main__',__file__=str(path)))
        added=set(bpy.data.objects)-before
        bpy.ops.object.select_all(action='DESELECT')
        root=bpy.data.objects.new(key.upper(),None)
        root.empty_display_type='CIRCLE'
        root.empty_display_size=65
        c=bpy.data.collections.new(key.upper()+' | study 08')
        bpy.context.scene.collection.children.link(c)
        c.objects.link(root)
        for o in sorted(added,key=lambda q:q.name):
            for a in list(o.users_collection):a.objects.unlink(o)
            c.objects.link(o)
            if not o.parent:o.parent=root
        xyz,k,yaw=G[key]
        root.scale=[k*.001]*3
        root.location=V(xyz)*.001
        root.rotation_euler[2]=yaw
        bpy.context.view_layer.update()
        if key in ('hero','blue','dome'):
            root.location.z-=bounds(root)['min'][2]
            bpy.context.view_layer.update()
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        b=m.node_tree.nodes.get('Principled BSDF')
        if b and not b.inputs['Base Color'].is_linked:
            m.diffuse_color=(*b.inputs['Base Color'].default_value[:3],b.inputs['Alpha'].default_value)
def studio(sc):
    c=bpy.data.collections.new('STUDIO | camera and lighting')
    sc.collection.children.link(c)
    def node(name,data,pt,aim=None):
        o=bpy.data.objects.new(name,data);c.objects.link(o)
        o.location=pt
        if aim:o.rotation_euler=(V(aim)-V(pt)).to_track_quat('-Z','Y').to_euler()
        return o
    sc.world=bpy.data.worlds.new('Pearl gray')
    w=sc.world;w.use_nodes=True
    n=w.node_tree.nodes;link=w.node_tree.links.new
    bg=n['Background'];bg.inputs['Color'].default_value=(.72,.78,.88,1);bg.inputs['Strength'].default_value=.39
    # A seamless cyclorama surrounding the sculpture, out of the exported model.
    arc=[(1.12+.92*math.sin(t*math.pi/42),-.0782+.92*(1-math.cos(t*math.pi/42))) for t in range(22)]+[(2.04,4)]
    v=[(r*math.cos(q*math.pi/64),r*math.sin(q*math.pi/64),z) for r,z in arc for q in range(128)]
    f=[tuple(range(128))]
    for j in range(len(arc)-1):
        for i in range(128):
            a=128*j+i;b=128*j+(i+1)%128
            f.append((a,a+128,b+128,b))
    mesh=bpy.data.meshes.new('Seamless studio')
    mesh.from_pydata(v,[],f);mesh.update()
    for p in mesh.polygons:p.use_smooth=True
    floor=bpy.data.objects.new('STUDIO | sweep',mesh)
    floor.visible_camera=True
    c.objects.link(floor)
    m=bpy.data.materials.new('Stone | background');m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.39,.405,.426,1);b.inputs['Roughness'].default_value=.72
    b.inputs['Emission Color'].default_value=(.58,.61,.66,1)
    b.inputs['Emission Strength'].default_value=.26
    floor.data.materials.append(m)
    for name,pt,aim,power,size,rgb in [
        ('01 Softbox',(-.82,-1.21,1.83),(0,0,.47),89,1.12,(1,.914,.84)),
        ('02 Broad fill',(1.17,-.71,.93),(0,0,.42),42,1.14,(.78,.855,1)),
        ('03 Strip edge',(.51,1.15,1.71),(.1,.07,.64),108,.86,(1,.92,.83)),
        ('04 Strip cool',(-1.31,.51,.89),(-.05,0,.5),38,.72,(.74,.82,1))]:
        light=bpy.data.lights.new(name,'AREA');light.shape='DISK';light.size=size
        light.energy=power;light.color=rgb
        node(name,light,pt,aim)
    sc.camera=node('Portrait | 08',bpy.data.cameras.new('Portrait | 08'),(0,-2,.6))
    return c
def frame(sc,view,w,s):
    views={
      'front':((.018,-1.88,.605),(.016,0,.366),1.419,4/3),
      'wide':((-.08,-1.88,.643),(.003,.016,.369),1.343,1.109),
      'back':((1.16,1.47,.774),(.017,.038,.384),1.447,1.084),
      'reverse':((-1.14,1.54,.649),(-.054,.061,.414),1.448,1.145),
      'side':((1.57,-1.14,.709),(-.027,.066,.398),1.29,1.23),
      'rear':((1.50,1.12,.65),(-.011,.113,.41),1.32,1.13),
      'low':((1.372,-1.284,.348),(.017,.098,.396),1.378,1.166),
      'blue':((-.171,-1.19,.225),(-.193,-.069,.167),.391,.88),
      'dome':((.29,-1.18,.288),(.219,-.036,.19),.439,1.31),
      'domeback':((.64,.93,.298),(.215,-.035,.18),.441,1.24),
      'blueback':((-.49,.98,.26),(-.19,-.07,.156),.39,1),
      'hero':((.01,-1.24,.836),(-.015,.004,.783),.398,.835),
      'heroalt':((1.08,-1.26,.66),(-.026,0,.734),.557,.98),
      'herohead':((.97,-.82,.82),(-.043,0,.823),.273,.95)
    }
    pos,aim,extent,aspect=views.get(view,views['wide'])
    cam=sc.camera
    cam.data.shift_x=cam.data.shift_y=0
    if view.startswith('photo'):
        yaw,pitch,dist,scale,x,y=json.loads((I/'angles.json').read_text('utf8'))[view[-1]]
        a=math.radians(yaw);t=math.radians(pitch)
        aim=V((0,0,.400))
        pos=aim+V((math.sin(a)*math.cos(t),-math.cos(a)*math.cos(t),math.sin(t)))*(dist/1000)
        aspect=4/3;extent=1.440/scale
        cam.data.shift_x=(540-x)/1440;cam.data.shift_y=(y-720)/1440
    cam.location=pos;cam.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
    cam.data.lens=36*(V(pos)-V(aim)).length/extent;cam.data.clip_start=.004;cam.data.clip_end=130
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU';sc.cycles.samples=s;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
    sc.cycles.max_bounces=6;sc.cycles.transparent_max_bounces=18
    sc.render.resolution_x=w; sc.render.resolution_y=round(w*aspect);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.view_settings.exposure=-.95
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.filepath='//preview.png'
    sc.unit_settings.system='NONE'
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active; sp.clip_start=.001;sp.clip_end=180
                sp.overlay.show_overlays=False; sp.shading.color_type='MATERIAL'
                sp.region_3d.view_distance=1.5;sp.region_3d.view_location=(0,0,.417)
                sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=10
def run():
    mode=cfg['mode']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    if mode=='blend':bpy.ops.wm.open_mainfile(filepath=str(I/'figures.blend'),load_ui=False,use_scripts=False)
    elif mode=='glb':bpy.ops.import_scene.gltf(filepath=str(I/'figures.glb'))
    else:assemble()
    bpy.context.view_layer.update()
    groups={k:bounds(bpy.data.objects[k.upper()]) for k in cfg['parts']}
    if mode=='build':
        bpy.ops.export_scene.gltf(filepath=str(W/'figures.glb'),export_format='GLB',export_animations=False,export_yup=True,export_apply=True,export_extras=False,export_cameras=False,export_lights=False,export_image_format='AUTO')
    sc=bpy.context.scene
    if mode!='blend':studio(sc)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    if mode=='build':
        anchor=bpy.data.objects.new('Main figure | complete',None)
        sc.collection.objects.link(anchor);anchor.empty_display_size=.085
        for k in ('HERO','REGALIA'):
            if bpy.data.objects.get(k):bpy.data.objects[k].parent=anchor
        for m in bpy.data.materials:
            if m.name.startswith('BLUE_painted'):m.diffuse_color=(.053,.114,.43,1)
            if m.name.startswith('BLUE_matte'):m.diffuse_color=(.73,.586,.518,1)
        frame(sc,'wide',1240,48)
        bpy.ops.wm.save_as_mainfile(filepath=str(W/'figures.blend'),compress=True,relative_remap=False)
    if cfg['view']!='none':
        frame(sc,cfg['view'],cfg['width'],cfg['samples'])
        sc.render.filepath=str(W/'preview.png')
        bpy.ops.render.render(write_still=True)
    (W/'measured.json').write_text(json.dumps(dict(attempt=cfg['attempt'],completed=True,version=bpy.app.version_string,config=cfg,groups=groups,materials=[m.name for m in bpy.data.materials]),ensure_ascii=False,indent=2,allow_nan=False),'utf8')
try:run()
except BaseException:
    (W/'diagnostic.txt').write_text(traceback.format_exc()[:14000],'utf8')
    raise
