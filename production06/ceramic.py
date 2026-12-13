"""Pilot proposal. This is untrusted production input; run only inside the producer."""
from pathlib import Path
import math, bpy
from math import sin, cos, pi
from mathutils import Vector

root=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.length_unit='MILLIMETERS'
def pigment(name,color,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    r=tuple(((int(color[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))
    m.diffuse_color=(*r,1)
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(*r,1)
    n.inputs['Roughness'].default_value=rough
    n.inputs['Metallic'].default_value=0
    return m

outer=pigment('Celadon','498782',.57)
inner=pigment('Porcelain','F3E7CC',.40)
line=pigment('Honey','BF7740',.5)
clay=pigment('Stoneware','B77951',.81)
def object_mesh(name,vertices,faces,ids):
    mesh=bpy.data.meshes.new(name+' Mesh')
    mesh.from_pydata([tuple(u*.001 for u in v) for v in vertices],[],faces)
    mesh.update()
    part=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(part)
    slots=list(dict.fromkeys(ids))
    for mat in slots:mesh.materials.append(mat)
    for face,m in zip(mesh.polygons,ids):
        face.material_index=slots.index(m)
        face.use_smooth=True
    return part

# Cross section from bottom center around the rim down to the floor of the cup.
profile=[]
def ring(r,z,wave=0,mat=outer):
    profile.append((r,z,wave,mat))
ring(0,4,0,clay)
ring(22,4,0,clay)
ring(26,3.9,0,clay)
ring(28,3.1,0,clay)
ring(29,1,0,clay)
ring(29.6,.22,0,clay)
ring(30.1,0,0,clay)
ring(32.2,0,0,clay)
ring(32.85,.28,0,clay)
ring(33.2,.95,0,clay)
ring(33.45,4.9,0,clay)
ring(33.7,5.5)
ring(34.7,6.1)
ring(36.3,7.2,.13)
ring(37.8,8.8,.31)
ring(38.8,10.6,.63)
ring(39.6,13,.86)
for i in range(35):
    u=i/34
    z=15+59*u
    t=max(0,min(1,(z-61)/13))
    ring(40.05+4.35*u+.42*sin(pi*u),z,.94*(1-t*t*(3-2*t)))
ring(44.55,76)
ring(44.68,78)
ring(44.89,81)
ring(45.03,83.2,0,line)
ring(45.09,84.15)
ring(45.23,86.8)
ring(45.49,91.5)
ring(45.57,93.8)
ring(45.44,94.7,0,line)
ring(45.12,95.35,0,line)
ring(44.53,95.82,0,line)
ring(43.71,96,0,inner)
ring(42.85,95.86,0,inner)
ring(42.06,95.25,0,inner)
ring(41.72,94.54,0,inner)
ring(41.61,93.15,0,inner)
ring(41.14,83,0,inner)
for i in range(17):
    u=1-i/16
    ring(36.1+4.4*u+.42*sin(pi*u),17+56*u,0,inner)
ring(35.6,14.9,0,inner)
ring(34.5,12.8,0,inner)
ring(32.5,11.3,0,inner)
ring(29.6,10.3,0,inner)
ring(24,10,0,inner)
ring(0,10,0,inner)

n=320
v=[];f=[];ids=[];rows=[]
for radius,z,wave,mat in profile:
    row=[]
    for j in range(n if radius else 1):
        angle=j*2*pi/n
        q=.5+.5*cos(32*angle)
        r=radius+wave*(1.08-2*(q**1.8))
        row.append(len(v))
        v.append((r*cos(angle),r*sin(angle),z))
    if rows:
        prev=rows[-1]
        for j in range(n):
            k=(j+1)%n
            if len(prev)==1: face=(prev[0],row[k],row[j])
            elif len(row)==1: face=(prev[j],prev[k],row[0])
            else: face=(prev[j],prev[k],row[k],row[j])
            f.append(face);ids.append(profile[len(rows)-1][3])
    rows.append(row)
body=object_mesh('Vessel',v,f,ids)

# A curved strap with a softly flattened cross section and broad attachment pads.
def path(t):
    a=pi*t
    return Vector((40.5+2.25*cos(a)+(34-.25*cos(a))*sin(a)**1.02,0,52+27*cos(a)+3.35*sin(a)**2))
v=[];f=[]
steps=96;seg=32
for i in range(steps+1):
    t=i/steps
    center=path(t)
    tan=(path(min(t+.0001,1))-path(max(0,t-.0001))).normalized()
    normal=Vector((-tan.z,0,tan.x))
    flare=math.exp(-(min(t,1-t)/.095)**2)
    for j in range(seg):
        a=2*pi*j/seg
        x=math.copysign(abs(cos(a))**.83,cos(a))
        y=math.copysign(abs(sin(a))**.83,sin(a))
        p=center+normal*x*(5.55+2.7*flare)+Vector((0,y*(7.35+2.4*flare),0))
        v.append(tuple(p))
    if i:
        for j in range(seg):
            a=(i-1)*seg+j;b=(i-1)*seg+(j+1)%seg
            f.append((a,a+seg,b+seg,b))
f.extend([tuple(range(seg)),tuple(range(steps*seg+seg-1,steps*seg-1,-1))])
handle=object_mesh('Handle',v,f,[outer]*len(f))
for obj in (body,handle):
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(False)
for obj in (body,handle): obj.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'cup.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(root/'cup.glb'),export_format='GLB',use_selection=True,
                          export_animations=False,export_yup=True,export_normals=True,
                          export_materials='EXPORT',export_extras=False)
