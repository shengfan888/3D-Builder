"""Original geometry, light and lenses. Z up. Angles and poses are synthetic examples only."""
import bpy,math,json,time,sys,traceback,random
import numpy as np
from math import sin,cos,pi,radians,atan2
from pathlib import Path
from mathutils import Vector,Matrix
I=Path(__file__).resolve().parent
W=Path.cwd()
C=json.loads((I/'plan.json').read_text())
def note(*x):
    with (W/'progress.txt').open('a',encoding='utf8') as f:print(*x,file=f)
def color(s):
    return tuple(((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])+(1.,)
def mat(name,c,rough=.44,metal=0,tone=None,size=5,bump=.0,stretch=(1,1,1),coat=0):
    m=bpy.data.materials.new(name);m.diffuse_color=color(c);m.use_nodes=True
    n=m.node_tree.nodes;link=m.node_tree.links.new;bs=n.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=color(c)
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal;bs.inputs['Coat Weight'].default_value=coat
    if tone:
        tc=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeVectorMath');s.operation='MULTIPLY';s.inputs[1].default_value=stretch
        link(tc.outputs['Generated'],s.inputs[0])
        v=n.new('ShaderNodeTexNoise');v.inputs['Scale'].default_value=size;v.inputs['Detail'].default_value=3
        link(s.outputs[0],v.inputs[0])
        a=n.new('ShaderNodeValToRGB');a.color_ramp.elements[0].position=.24;a.color_ramp.elements[0].color=color(c)
        a.color_ramp.elements[1].position=.76;a.color_ramp.elements[1].color=color(tone)
        link(v.outputs['Fac'],a.inputs[0]);link(a.outputs[0],bs.inputs['Base Color'])
        if bump:
            q=n.new('ShaderNodeBump');q.inputs['Strength'].default_value=bump;q.inputs['Distance'].default_value=.012
            link(v.outputs['Fac'],q.inputs['Height']);link(q.outputs[0],bs.inputs['Normal'])
    return m
def mesh(name,v,f):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return o
S=1;D=Vector((0,0,0))
def end(o,name,p,m,bevel=0,rot=(0,0,0),smooth=False):
    o.name=name;o.location=D+Vector(p)*S;o.rotation_euler=rot
    if m:o.data.materials.append(m)
    if smooth:
        for q in o.data.polygons:q.use_smooth=True
    if bevel:
        b=o.modifiers.new('edge','BEVEL');b.segments=4;b.width=bevel*S;b.harden_normals=True
        wn=o.modifiers.new('normals','WEIGHTED_NORMAL');wn.keep_sharp=True
    return o
def box(p,dim,m,b=0,r=(0,0,0),name='Panel'):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.object;o.data.transform(Matrix.Diagonal([S*v for v in dim]+[1]))
    return end(o,name,p,m,b,r)
def can(p,rad,h,m,b=0,r=(0,0,0),ell=1,name='Turned'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=S*rad,depth=h*S)
    o=bpy.context.object;o.data.transform(Matrix.Diagonal([1.,ell,1.,1.]))
    for q in o.data.polygons:q.use_smooth=len(q.vertices)==4
    return end(o,name,p,m,b,r)
def egg(p,r,m,rot=(0,0,0),name='Ovoid'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=56,ring_count=32,radius=S)
    o=bpy.context.object;o.data.transform(Matrix.Diagonal(list(r)+[1]))
    return end(o,name,p,m,0,rot,True)
def rod(a,b,r,m,r2=None,name='Dowel'):
    t=Vector(b)-Vector(a);p=(Vector(b)+Vector(a))*.5
    bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r*S,radius2=(r2 or r)*S,depth=S*t.length)
    o=bpy.context.object
    for q in o.data.polygons:q.use_smooth=len(q.vertices)==4
    return end(o,name,p,m,min(r,t.length)*.12,t.to_track_quat('Z','Y').to_euler())
def ring(p,rad,wire,m,rot=(pi/2,0,0),name='Rim'):
    bpy.ops.mesh.primitive_torus_add(major_radius=rad*S,minor_radius=wire*S,major_segments=96,minor_segments=12)
    return end(bpy.context.object,name,p,m,0,rot,True)
def contour(name,path,dep,p,m,b=.015,rot=(0,0,0)):
    v=[(x*S,y*S,z*S) for y in [-dep/2,dep/2] for x,z in path]
    n=len(path);f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    return end(mesh(name,v,f),name,p,m,b,rot)
def arch(ro,ri,h):
    return [(ro,0)]+[(ro*cos(a),h+ro*sin(a)) for a in np.linspace(0,pi,73)]+[(-ro,0),(-ri,0)]+[(ri*cos(a),h+ri*sin(a)) for a in np.linspace(pi,0,73)]+[(ri,0)]
def make_mats():
    global ink,verd,bronze,sun,orange,china,linen,oak,teak,wall,dark,ivory,cream,latte,forest,rust,olive,sky,shade,glass,grain,clay,navy
    ink=mat('Indigo','132939',.34)
    verd=mat('Lagoon stoneware','044754',.235,0,'218d8e',6,.08,coat=.32)
    bronze=mat('Satin brass','d99f4d',.28,.82,'fcd792',14,.06)
    sun=mat('Pollen','f6b131',.42)
    orange=mat('Persimmon','b83410',.24,0,'f8692d',12,.096,coat=.35)
    china=mat('Ivory ceramic','e3d3b0',.33,0,'fffae9',42,.13)
    linen=mat('Woven oat','b89d7d',.68,0,'f5e1c6',125,.4)
    oak=mat('Oiled ash','a7744a',.38,0,'e3b888',6,.12,(.5,10,8))
    teak=mat('Walnut','492818',.34,0,'a96635',4,.12,(.8,12,5))
    wall=mat('Plaster','d7c8b3',.79,0,'f4eee1',6,.14)
    dark=mat('Iron','272522',.36,.28)
    ivory=mat('Paper','fff7de',.62)
    cream=mat('Travertine','ba9b7e',.5,0,'f7e7c9',23,.3,(1,1,4))
    latte=mat('Camel','c68b59',.63)
    forest=mat('Bark','3d4421',.63,0,'809648',5,.12)
    rust=mat('Vermilion','c44a29');olive=mat('Moss boucle','587041',.72,0,'aab36d',96,.46)
    sky=mat('Sea','5d8f96');shade=mat('Clay pink','dc9370')
    glass=mat('Window','eaf8fa');n=glass.node_tree.nodes.get('Principled BSDF')
    n.inputs['Emission Color'].default_value=color('fffcf4');n.inputs['Emission Strength'].default_value=2.0
    grain=mat('Natural cork','432714',.66,0,'b57e41',36,.22)
    clay=mat('Unglazed','b8401b',.6,0,'f59467',45,.19)
    navy=mat('Deep teal','063d47',.31)
def tide():
    can((0,0,.064),1.21,.128,teak,.032,ell=.69,name='Foot')
    can((0,0,.143),1.18,.042,bronze,.009,ell=.69,name='Reveal')
    can((0,0,.252),1.235,.213,china,.046,ell=.70,name='Plinth')
    contour('Vault',arch(1.01,.505,1.09),.77,(0,0,.334),verd,.075)
    for y in (-1,1):
        for i in range(5):
            a=.61+.07*i
            contour('Raised line',arch(a+.011,a-.011,1.082),.024,(0,.384*y,.342),verd,.0045)
        can((.747,.405*y,.735),.161,.078,bronze,.017,(pi/2,0,0),name='Sun seal')
        can((.747,.447*y,.735),.124,.014,navy,.004,(pi/2,0,0))
        ring((.747,.456*y,.735),.113,.0055,bronze)
        for i in range(12):
            a=i*pi/6
            box((.747+.079*sin(a),.456*y,.735+.079*cos(a)),(.009,.009,.039 if i%3==0 else .025),bronze,.002,(0,a,0),'Mark')
        can((.747,.456*y,.735),.042,.014,bronze,.006,(pi/2,0,0))
    rod((0,0,1.48),(0,0,1.98),.031,bronze)
    can((0,0,1.85),.089,.083,bronze,.009)
    egg((0,0,1.225),(.371,.371,.371),orange,name='Glazed pendant')
    can((0,0,1.58),.069,.073,bronze,.01)
    can((0,0,.78),.045,.19,bronze,.01)
    for i in range(4):
        can((0,0,.39+.067*i),.417-.045*i,.085,china,.025)
    can((0,0,.639),.215,.068,bronze,.024)
    egg((0,0,.707),(.103,.103,.078),bronze)
    for y in [-1,1]:
        for i in range(3):
            can((-.757,.385*y,.58+i*.112),.024,.016,bronze,.006,(pi/2,0,0))
def chair():
    for sx in [-1,1]:
        for sy in [-1,1]:
            rod((sx*.68,sy*.632,.012),(sx*.482,sy*.429,1.065),.051,teak,.084)
            rod((sx*.677,sy*.629,.008),(sx*.671,sy*.623,.074),.053,bronze,.054)
        rod((sx*.555,-.518,.68),(sx*.555,.518,.68),.038,teak)
        rod((sx*.524,.456,.973),(sx*.606,.535,2.091),.068,teak,.052)
    rod((-.556,.046,.678),(.556,.046,.678),.041,teak)
    can((0,0,1.041),.826,.159,teak,.045,ell=.935,name='Rail')
    can((0,-.016,1.17),.79,.192,olive,.085,ell=.93,name='Padded seat')
    for i in range(-3,4):
        x=i*.139;u=x*1.18;rod((x,.505,1.192),(u,math.sqrt(.894**2-u**2)-.128,2.028),.025,teak,.03)
    N=56;v=[];f=[]
    for j in range(N+1):
        a=-1.162+2.324*j/N
        for d,z in [(0,0),(.105,0),(.105,.349),(0,.349)]:
            v.append(((.845+d)*sin(a),(.845+d)*cos(a)-.128,1.896+z-.118*(a/1.162)**2))
    for j in range(N):
        for k in range(4):
            a=j*4+k;b=j*4+(k+1)%4;f.append((a,b,b+4,a+4))
    f.extend([(0,3,2,1),tuple(range(N*4,N*4+4))])
    o=mesh('Bent back',v,f);end(o,'Bent back',(0,0,0),teak,.028)
    for a in [-.78,.78]:
        x,y=sin(a)*.849,cos(a)*.849-.128
        rod((x,y,2.032),(x-.014*sin(a),y-.014*cos(a),2.032),.031,bronze)
def book(x,y,z,w,h,m):
    box((x,y,z+h/2),(w,.227,h),m,.005)
    for k in [.12,.21,.76]:
        box((x,y-.114,z+k*h),(w*.76,.004,.008),bronze if m!=ivory else ink)
def printwork(x,z,w,h,style):
    box((x,3.328,z),(w,.068,h),teak,.011)
    box((x,3.288,z),(w-.044,.012,h-.044),ivory)
    box((x,3.276,z),(w*.848,.016,h*.863),[latte,navy,shade][style])
    if style==0:
        can((x+w*.155,3.265,z+h*.219),w*.14,.007,rust,0,(pi/2,0,0))
        for i in range(7):
            q=w*(.093+i*.03)
            contour('Ink',arch(q+.019,q,h*.277),.006,(x-.085*w,3.253,z-.416*h),ink)
    if style==1:
        can((x,3.25,z+.015),w*.308,.014,sun,.002,(pi/2,0,0))
        for i in range(6):
            box((x,3.23,z-i*.067),(.694*w,.008,.032),navy)
    if style==2:
        for i in range(3):
            can((x+(.12 if i==1 else -.09)*w,3.249-.018*i,z+(.16-i*.16)*h),w*.216,.012,[ivory,rust,ink][i],0,(pi/2,0,0))
def plant(x,y,z,h):
    can((x,y,z+.116*h),.135*h,.232*h,clay,.018*h)
    can((x,y,z+.235*h),.149*h,.036*h,clay,.009*h)
    can((x,y,z+.255*h),.129*h,.01*h,grain)
    for j in range(11):
        a=j*2.4;d=.142+.124*sin(j*4.414)
        q=Vector((x+d*h*cos(a),y+d*h*sin(a),z+(.52+.029*j)*h))
        rod((x,y,z+.247*h),q,.0045*h,forest)
        vec=Vector((.14*cos(a),.14*sin(a),.125+.09*sin(a*3)))*h
        egg(q+vec*.511,(.062*h,.014*h,.54*vec.length),forest,vec.to_track_quat('Z','Y').to_euler())
def vase(x,y,z,s,m):
    egg((x,y,z+.19*s),(.19*s,.19*s,.2*s),m)
    can((x,y,z+.361*s),.072*s,.19*s,m,.016*s)
    can((x,y,z+.456*s),.051*s,.005*s,dark)
def studio():
    for j in range(15):
        box((0,-4.09+j*.535,-.04),(9,.531,.08),oak,.006)
    box((0,3.45,2),(9,.14,4.2),wall)
    box((0,-4.43,2),(9,.12,4.2),wall)
    box((4.38,-.4,2),(.14,8.3,4.2),wall)
    for j in [3.36,-4.36]:
        box((0,j,.068),(8.7,.064,.136),ivory,.004)
    box((4.29,-.4,.068),(.07,7.8,.136),ivory)
    window=box((-4.48,-.5,1.75),(.04,8.4,4.2),glass)
    window.visible_shadow=False
    ceiling=box((0,-.49,3.846),(9.44,8.68,.06),ivory)
    ceiling.visible_shadow=False
    for j in range(8):box((-4.29,3.4-j*1.04,1.68),(.1,.055,4.3),oak)
    for j in range(2):box((-4.29,-.4,.51+2.21*j),(.1,8,.05),oak)
    for j in [-4.27,4.27]:
        for i in range(15):
            egg((j*.96,3.16-i*.052,1.8),(.047,.046,2.33),linen)
    box((0,2.953,.524),(5.46,.708,.694),teak,.023)
    box((0,2.958,.88),(5.585,.752,.069),oak,.013)
    for j in range(6):
        x=-2.272+j*.909
        box((x,2.588,.527),(.892,.053,.621),teak,.01)
        if j in (1,4):
            for i in range(18):
                box((x-.396+i*.046,2.555,.528),(.017,.011,.578),oak,.004)
        can((x+(.285 if j%2==0 else -.285),2.527,.552),.026,.065,bronze,.004,(pi/2,0,0))
        for q in [-1,1]:rod((x+.3,2.95+.22*q,0),(x+.285,2.95+.219*q,.195),.036,teak,.046)
    printwork(-1.18,2.132,1.283,1.646,0)
    printwork(.236,2.21,1.046,1.224,1)
    printwork(1.635,1.985,1.181,1.49,2)
    plant(-2.21,2.88,.915,1.255)
    for j,m in enumerate([sky,ivory,ink,rust]):
        box((-1.153-.021*j,2.893,.942+.051*j),(.628,.397,.05),m,.004,(0,0,-.11+j*.054))
    vase(-1.161,2.876,1.113,.647,china)
    for j,m in enumerate([rust,ivory,latte,teak,sky,navy,shade,ivory,teak]):
        book(-.46+j*.095,2.736,.916,.087,.317+sin(j*3.45)*.083,m)
    vase(.756,2.829,.914,1.061,clay);vase(1.154,2.861,.916,.824,verd)
    can((2.162,2.928,.971),.178,.109,cream,.016)
    rod((2.162,2.928,.971),(2.162,2.928,1.553),.037,bronze)
    egg((2.162,2.928,1.585),(.343,.343,.227),china)
    can((2.162,2.928,1.522),.334,.087,china,.027)
    plant(3.54,2.016,0,2.32)
    for j in [-2.535,-1.15,.24,1.63]:
        box((4.243,j,2.03),(.094,1.29,3.49),oak,.018)
        for i in range(10):box((4.19,j-.56+.123*i,2.03),(.052,.052,3.473),teak,.011)
    for i in range(3):
        x=-1.46+i*1.19
        box((x,-3.765,.323),(1.181,1.05,.611),linen,.142)
        box((x,-4.103,.804),(1.172,.404,.731),linen,.127,(-.12,0,0))
    box((0,-2.46,.013),(4.54,2.483,.026),linen,.01)
def build(which):
    global S,D,sc,camera
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(53);sc=bpy.context.scene;S=1;D=Vector((0,0,0));make_mats()
    if which in ['arch','seat']:
        (tide if which=='arch' else chair)()
    target=list(sc.objects)
    if C['mode'] in ('objects','refresh') and target:
        bpy.context.view_layer.update()
        npz={};verts=[];faces=[];n=0;idx=[];parts=[]
        dg=bpy.context.evaluated_depsgraph_get()
        for i,o in enumerate(target):
            ob=o.evaluated_get(dg);g=ob.to_mesh();g.calc_loop_triangles()
            v=np.array([ob.matrix_world@a.co for a in g.vertices])
            f=np.array([list(a.vertices) for a in g.loop_triangles],dtype=np.int32)
            verts.append(v);faces.append(n+f);n+=len(v);idx.extend([i]*len(f))
            parts.append(o.name);ob.to_mesh_clear()
        np.savez_compressed(W/(which+'.npz'),v=np.vstack(verts),f=np.vstack(faces),idx=np.array(idx),names=np.array(parts))
        bpy.ops.export_scene.gltf(filepath=str(W/(which+'.glb')),export_format='GLB',export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT')
    S={'arch':7.4,'seat':2.26,'room':1}[which];D=Vector((0,0,-S*.77 if which=='arch' else 0))
    studio()
    if which=='arch':
        can((0,0,.734),.532,.072,oak,.012)
        can((0,0,.452),.161,.571,teak,.018)
        for j,m in enumerate([ink,ivory]):box((-.324,.197,.786+j*.028),(.195,.272,.027),m,.006,(0,0,-.33+j*.031))
        vase(-.31,.231,.816,.549,china)
    if which=='room':
        box((3.519,-.129,.295),(1.125,2.842,.504),olive,.091)
        box((3.901,-.129,.682),(.382,2.862,.838),olive,.118,(0,.103,0))
        for j in [-1,1]:
            box((3.292,-.129+j*.642,.536),(.977,1.258,.226),olive,.077)
            box((3.566,-.129+j*.848,.867),(.216,.543,.543),linen if j>0 else rust,.11,(.22,.26,.09))
        can((1.741,-.032,.421),.691,.096,cream,.023)
        can((1.741,-.032,.187),.364,.376,teak,.026)
        vase(1.732,-.09,.465,.805,verd)
    def area(pos,power,dia,colour,aim=(0,0,.86)):
        light=bpy.data.lights.new('Softbox','AREA');light.energy=power*S*S;light.shape='DISK';light.size=dia*S;light.color=colour
        o=bpy.data.objects.new('Softbox',light);sc.collection.objects.link(o);o.location=D+Vector(pos)*S;o.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    area((-3.82,-1.82,3.63),364,3.54,(.96,.972,1))
    area((2.75,.683,3.74),87,2.718,(.84,.908,1))
    area((-.511,2.173,3.718),161,1.824,(1,.914,.799))
    sun=bpy.data.lights.new('Afternoon','SUN');sun.energy=4.21;sun.angle=.045;sun.color=(1,.947,.887)
    o=bpy.data.objects.new('Afternoon',sun);sc.collection.objects.link(o);o.location=D+Vector((-2,-4,3))*S
    o.rotation_euler=Vector((1,.46,-.51)).to_track_quat('-Z','Y').to_euler()
    for j in [-3.26,-1.63,-.36,1.47]:
        box((-3.86,j,2.431),(.035,.124,4.32),wall)
    box((-3.918,-1.722,2.741),(.033,5.22,.117),wall)
    world=bpy.data.worlds.new('Sky');sc.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.83,.925,1,1)
    world.node_tree.nodes.get('Background').inputs[1].default_value=.57
    camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Practice camera'));sc.collection.objects.link(camera);sc.camera=camera
    camera.data.sensor_fit='HORIZONTAL';camera.data.sensor_width=36;camera.data.clip_end=300
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=C['spp'];sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=3;sc.cycles.sample_clamp_indirect=4
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-.48
    sc.render.resolution_x=C['size'];sc.render.resolution_y=round(C['size']*1.095);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=93
    sc.render.use_persistent_data=True
    S=1;D=Vector((0,0,0))
def poses():
    # eye, aim, lens, f stop. Every lesson diagram is derived from these same coordinates.
    p={}
    for which in ['arch','seat']:
        a=which=='arch';at=[0,0,1.19 if a else 1.136]
        for i,(az,el) in enumerate([(-23,13),(-5,13),(13,13),(31,13),(31,34),(47,34),(66,19),(98,14),(146,15),(193,16)]):
            d=5.08 if a else 4.92
            r=d*cos(radians(el));cam=[r*sin(radians(az)),-r*cos(radians(az)),at[2]+d*sin(radians(el))]
            p[which+str(i)]=(which,cam,at,53 if a else 54,4.4 if a else 5)
        if a:
            p['near0']=(which,[.764,-3.23,1.51],[.38,-.183,.879],52,2.95)
            p['near1']=(which,[.764,-1.92,.787],[.747,-.44,.735],59,3.21)
            p['near2']=(which,[1.316,-1.822,.895],[.747,-.44,.735],59,3.21)
        else:
            p['join0']=(which,[.324,-1.478,2.44],[.374,.376,1.895],52,3.46)
            p['join1']=(which,[-.054,-.228,2.122],[.582,.454,2.036],60,7.2)
            p['join2']=(which,[.279,-.432,2.12],[.582,.454,2.036],60,7.2)
    for i in range(6):
        x=-1.99+i*.807
        p['line'+str(i)]=('room',[x,1.064,1.624],[x,3.02,1.624],30,8)
    src=[([-1.997,-1.712,1.527],[-1.515,2.9,1.295]),([-1.211,-1.284,1.527],[-.285,2.9,1.295]),([-.517,-.92,1.527],[1.074,2.9,1.295]),([.203,-.801,1.527],[2.813,2.885,1.295]),([.642,-.605,1.527],[3.823,1.897,1.157]),([.927,-.311,1.527],[3.7,.443,.907])]
    for i,(eye,at) in enumerate(src):p['space'+str(i)]=('room',eye,at,26,8)
    return p
def main():
    poseset=poses()
    (W/'poses.json').write_text(json.dumps(poseset,indent=1))
    for which in ['arch','seat','room']:
        names=[n for n in C['views'] if poseset[n][0]==which]
        if not names:continue
        build(which)
        for i,n in enumerate(names):
            _,eye,aim,lens,stop=poseset[n]
            camera.location=eye;d=Vector(aim)-Vector(eye)
            camera.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
            camera.data.lens=lens;camera.data.dof.use_dof=True;camera.data.dof.focus_distance=d.length;camera.data.dof.aperture_fstop=stop
            # f numbers in synthetic metre coordinates, widen aperture for tabletop sets.
            camera.data.dof.aperture_fstop=stop/({'arch':6.4,'seat':2.26,'room':1}[which])
            bpy.context.view_layer.update()
            if C['mode'] in ('objects','refresh') and not i:
                bpy.ops.wm.save_as_mainfile(filepath=str(W/(which+'.blend')),compress=True)
            if C['mode']!='objects':
                t=time.perf_counter();sc.render.filepath=str(W/(n+'.jpg'))
                bpy.ops.render.render(write_still=True)
                note(n,round(time.perf_counter()-t,2))
try:main()
except BaseException:
    (W/'trace.txt').write_text(traceback.format_exc(),encoding='utf8')
    raise

