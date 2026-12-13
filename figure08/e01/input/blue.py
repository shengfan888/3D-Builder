"""Blue horned headphone sitter. Blender 4.5, self contained geometry proposal.
Coordinates use reference-photo pixels. Front is -Y; ground is Z=0.
Does not clear, save, render, export, or create scene control objects.
"""
import bpy, math
from mathutils import Vector, Matrix
from math import sin, cos, pi, sqrt, exp

_blue_existing_objects=set(bpy.data.objects)
P='BLUE_'
def linear(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
def rgb(c):
    if isinstance(c,str): c=tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
    return tuple(linear(v) for v in c[:3])+(1,)
def mat(name,color,rough=.33,metal=0):
    m=bpy.data.materials.new(P+name); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=rgb(color)
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    return m
skin=mat('porcelain ivory','D9CDBB',.48)
skin.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.27
shell=mat('pearl lilac helmet','9297AF',.32,.10)
rim=mat('silver periwinkle rim','8596C0',.34,.10)
black=mat('glossy midnight earballs','101C29',.20,.10)
innerblack=mat('earball inset','070D1C',.32)
blue=mat('cobalt blue','303892',.39)
violet=mat('deep indigo hair shadow','2E337C',.35)
teal=mat('horn teal','357383',.35,.05)
silver=mat('antenna silver','A5A7B0',.25,.25)
lash=mat('ink indigo eyeliner','18163D',.44)
lip=mat('violet velvet lips','4B3663',.44)
lipdark=mat('mouth parting','393347',.42)
white=mat('eye lavender white','DFDCE4',.30)
iris=mat('periwinkle iris','354B81',.38)
irislight=mat('iris pale crescent','ADB5DA',.25)
pupil=mat('iris deep core','363E79',.30)
glint=mat('small eye gloss','EBEAF3',.20)
gradient=bpy.data.materials.new(P+'painted ceramic gradients'); gradient.use_nodes=True
gn=gradient.node_tree.nodes; gb=gn.get('Principled BSDF'); gb.inputs['Roughness'].default_value=.41
gb.inputs['Specular IOR Level'].default_value=.30
vc=gn.new('ShaderNodeVertexColor'); vc.layer_name='Col'; gradient.node_tree.links.new(vc.outputs['Color'],gb.inputs['Base Color'])
makeup=gradient.copy();makeup.name=P+'matte softly blended face paint'
makeup.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.61
makeup.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.18

def mesh(name,verts,faces,material,colors=None,sub=0):
    me=bpy.data.meshes.new(P+name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(P+name,me); bpy.context.collection.objects.link(ob); me.materials.append(material)
    for p in me.polygons:p.use_smooth=True
    if colors:
        a=me.color_attributes.new(name='Col',type='FLOAT_COLOR',domain='POINT')
        for d,c in zip(a.data,colors):d.color=rgb(c)
    if sub:
        mod=ob.modifiers.new('porcelain smooth surface','SUBSURF'); mod.levels=sub; mod.render_levels=sub
    return ob
def ell(name,loc,scale,material,segments=48,rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=loc)
    ob=bpy.context.object; ob.name=P+name; ob.scale=scale; ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
def cat(points,steps=8):
    ps=[Vector(p) for p in points]; out=[]
    for j in range(len(ps)-1):
        a=ps[max(0,j-1)];b=ps[j];c=ps[j+1];d=ps[min(len(ps)-1,j+2)]
        for k in range(steps):
            t=k/steps;out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    out.append(ps[-1]);return out
def tube(name,points,radii,material,sides=12,steps=7,colors=None):
    ps=cat(points,steps);vs=[];fs=[];cols=[]
    for i,p in enumerate(ps):
        f=i/(len(ps)-1)*(len(radii)-1);j=min(int(f),len(radii)-2);r=radii[j]*(1-(f-j))+radii[j+1]*(f-j)
        t=(ps[min(i+1,len(ps)-1)]-ps[max(0,i-1)]).normalized()
        u=t.cross(Vector((0,1,0)))
        if u.length<.01:u=t.cross(Vector((0,0,1)))
        u.normalize();v=t.cross(u).normalized()
        for k in range(sides):
            vs.append(p+r*(u*cos(k*2*pi/sides)+v*sin(k*2*pi/sides)))
            if colors:
                cf=i/(len(ps)-1)*(len(colors)-1);ci=min(int(cf),len(colors)-2);ct=cf-ci
                cols.append(tuple(colors[ci][z]*(1-ct)+colors[ci+1][z]*ct for z in range(3)))
        if i:
            for k in range(sides):fs.append(((i-1)*sides+k,(i-1)*sides+(k+1)%sides,i*sides+(k+1)%sides,i*sides+k))
    fs.append(tuple(range(sides-1,-1,-1)));fs.append(tuple((len(ps)-1)*sides+k for k in range(sides)))
    return mesh(name,vs,fs,gradient if colors else material,cols if colors else None)
def hx(s):return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))
def mix(a,b,t):return tuple(a[k]*(1-t)+b[k]*t for k in range(3))

# The helmet is visibly smooth and unsegmented on the back in refs 4/5.
ell('complete round rear helmet',(0,23,191),(100,73,94),shell,96,64)
# Pearl edge below the chin and up both temples, a continuous U-shaped band.
tube('continuous chin cradle',[(-90,-22,193),(-93,-36,158),(-77,-43,125),(-41,-41,105),(0,-36,101),(42,-41,106),(78,-41,126),(94,-25,162),(89,-16,195)], [7,8,7,6.5,6.5,6.5,7,8,7],rim,18,8)

def facewidth(z):return 86*(.93+.07/(1+exp(-(z-150)/13)))
def sculpt(x,z):
    g=lambda xx,zz,wx,wz:exp(-((x-xx)/wx)**2-((z-zz)/wz)**2)
    return -6.5*g(0,157,12,24)-5*g(0,144,17,11)-6*g(-42,142,29,20)-6*g(42,142,29,20)-3*g(0,126,25,9)-4*g(0,111,25,10)+3.7*g(-44,166,26,16)+3.7*g(44,164,26,16)
def falloff(q):return min(1,max(q,0)/.55)**2.2
def fy(x,z):
    r=max(.002,1-((z-187)/87)**2)
    q=max(.001,r-(x/facewidth(z))**2)
    return -15-68*sqrt(q)+sculpt(x,z)*falloff(sqrt(q/r))
def face_color(x,z,factor=1):
    c=hx('DECCBD')
    for color,u,v,dx,dz,alpha in [('B77991',50,143,29,17,.34),('948096',46,159,27,22,.43),('705C79',42,173,24,12,.61),('9B849B',0,128,16,11,.41),('85565B',0,141,10,4,.24)]:
        c=mix(c,hx(color),alpha*factor*exp(-((abs(x)-u)/dx)**2-((z-v)/dz)**2))
    return c
vs=[];fs=[];fc=[]
# Paint the soft tones into the continuous face mesh. Opaque painted discs would cast false shadows.
for j in range(97):
    a=pi*j/96; z=187+87*cos(a);w=facewidth(z)
    for k in range(144):
        p=2*pi*k/144;x=w*sin(a)*cos(p);y=-15+68*sin(a)*sin(p)
        c=hx('DECCBD')
        if sin(p)<0:
            y+=sculpt(x,z)*falloff(-sin(p))
            c=face_color(x,z,falloff(-sin(p)))
        vs.append((x,y,z));fc.append(c)
for j in range(96):
    for k in range(144):fs.append((j*144+k,(j+1)*144+k,(j+1)*144+(k+1)%144,j*144+(k+1)%144))
mesh('sculpted continuous face and cranium',vs,fs,makeup,fc)

def facial_line(name,xzs,rads,material,depth=1.2):
    return tube(name,[(x,fy(x,z)-depth,z) for x,z in xzs],rads,material,10,6)
def eye_patch(name,cx,cz,rx,up,down,tilt,material,paint=None,depth=.25,bulge=1.25,surface=None):
    # Smooth almond surface fitted to the sculpted cheek, not a floating eyeball.
    base=surface or fy
    N=64;R=12;vs=[(cx,base(cx,cz)-depth-bulge,cz)];cs=[mix(face_color(cx,cz),hx(paint[0]),.68)] if paint else [];fs=[]
    for j in range(1,R+1):
        r=j/R
        for k in range(N):
            a=k*2*pi/N;x=cx+rx*cos(a)*r; zz=(up if sin(a)>0 else down)*sin(a)*r;z=cz+zz+tilt*(x-cx)
            vs.append((x,base(x,z)-depth-bulge*(1-r*r)**1.6,z))
            if paint:cs.append(mix(face_color(x,z),mix(hx(paint[0]),hx(paint[1]),r),.68*(1-r*r)**.8))
    for k in range(N):fs.append((0,k+1,(k+1)%N+1))
    for j in range(R-1):
        a=1+j*N;b=a+N
        for k in range(N):fs.append((a+k,b+k,b+(k+1)%N,a+(k+1)%N))
    return mesh(name,vs,fs,makeup if paint else material,cs if paint else None)
def left_eye_surface(x,z):
    zz=z-160.2+.23*(x+45)
    rr=((x+45)/18.8)**2+(zz/(6.1 if zz>=0 else 8))**2
    return fy(x,z)-.25-1.25*max(0,1-rr)**1.6
eye_patch('left half open almond eye',-45,160.2,18.8,6.1,8,-.23,white)
# Half exposed iris has no large round staring pupil.
eye_patch('left visible blue iris',-47,158.8,8.9,5.5,6.1,-.19,iris,depth=.14,bulge=.08,surface=left_eye_surface)
eye_patch('left iris dark pupil',-46.3,158.5,2.8,3.7,4,-.1,pupil,depth=.29,bulge=.05,surface=left_eye_surface)
tube('left iris lower pale arc',[(x,left_eye_surface(x,z)-.37,z) for x,z in [(-53,155),(-48,152.9),(-42,154)]],[.3,.65,.22],irislight,10,6)
ell('small restrained eye highlight',(-49, left_eye_surface(-49,161)-.52,161),(.85,.25,1.1),glint,20,12)
facial_line('left upper dramatic lid',[(-66,173),(-60,169),(-50,166.5),(-40,162.6),(-27,157.3)],[.22,1.15,1.45,1.3,.25],lash,1.15)
facial_line('left lower fine lid',[(-63,160),(-58,154.5),(-49,151.7),(-39,152.9),(-28,157.5)],[.25,.7,.75,.6,.2],lash,.65)
eye_patch('closed right lilac eyelid',44,163.5,19.4,10.1,9.5,.032,skin,('C2B1C7','A392A1'),.065,1.25)
facial_line('right closed crescent eyeliner',[(23,161),(31,156),(42,153),(52,154),(61,159),(65,165)],[.3,1.25,1.7,1.7,1.25,.25],lash,1.05)
facial_line('right upper eyelid subtle crease',[(26,175),(38,179),(49,179),(59,175)],[.15,.4,.45,.12],lip,1.2)
for s,arr in [(-1,[(-61,160,-67,156),(-58,155,-64,150),(-53,152,-57,146),(-46,151,-48,146)]),(1,[(53,154,57,148),(58,156,64,150),(62,159,69,155),(64,163,71,162)])]:
    for i,(x,z,xx,zz) in enumerate(arr):facial_line(('left' if s<0 else 'right')+' tapered eyelash '+str(i),[(x,z),((x+xx)/2,(z+zz)/2-.6),(xx+(xx-x)*.10,zz-.5)],[1.05,.7,.06],lash,1.0)
# Paired forehead dots are intentionally offset above the inner eyes.
for x in (-16,15):ell('forehead indigo dot '+str(x),(x,fy(x,197)-.65,197),(4.3,1.1,4.4),lash,28,20)

# Nose bridge and philtrum blended into the shaped face, with a small upturned tip.
_nv=[(0,fy(0,144)-5.7,144)];_nf=[]
for j in range(1,13):
    r=j/12
    for k in range(64):
        a=k*2*pi/64;x=8.5*r*cos(a);z=144+8*r*sin(a)
        _nv.append((x,fy(x,z)-.12-5.6*(1-r*r)**2,z))
for k in range(64):_nf.append((0,1+k,1+(k+1)%64))
for j in range(11):
    for k in range(64):
        a=1+j*64;b=a+64;_nf.append((a+k,b+k,b+(k+1)%64,a+(k+1)%64))
mesh('blended softly upturned nose tip',_nv,_nf,makeup,[mix(face_color(x,z),hx('DECCBD'),.4*exp(-(x/7)**2-((z-144)/7)**2)) for x,y,z in _nv])
for x in (-4.5,4.5):ell('nostril subtle shadow '+str(x),(x,fy(x,141)-2.8,140.5),(1.6,.55,.8),lip,24,16)
facial_line('philtrum',[(0,138),(0,134)],[.25,.15],skin,.8)
# Soft lip relief blends at every outer edge, retaining a rounded cupid bow.
def lip_relief(name,width,upper):
    vs=[];fs=[];cs=[];nx=48;ny=18
    for j in range(ny+1):
        v=j/ny
        for i in range(nx+1):
            u=i/nx;x=(u*2-1)*width;arch=sin(pi*u)**.72
            if upper:
                low=125.6;high=125.7+arch*(4.3+.9*exp(-((abs(x)-3.8)/2.2)**2))
            else:low=125.5-arch*7.0;high=125.6
            z=low+(high-low)*v;weight=sin(pi*u)**.75*sin(pi*v)**.7
            vs.append((x,fy(x,z)-.08-(3.6 if upper else 4.4)*weight,z))
            cs.append(mix(face_color(x,z),hx('655080' if upper else '73618D'),weight**.42))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;b=a+nx+1;fs.append((a,a+1,b+1,b))
    return mesh(name,vs,fs,makeup,cs)
lip_relief('upper cupid bow',13.4,True)
lip_relief('rounded lower lavender lip',11.9,False)
facial_line('mouth dark separation',[(-10.5,125.8),(-5,126),(0,125.6),(6,125.7),(10.5,125.5)],[.1,.4,.5,.4,.1],lipdark,.45)

# A continuous fitted hair shell connects all sculpted locks. Its lower edge
# follows the fringe then descends only at the temples, leaving cheeks clear.
_hv=[];_hf=[];_hc=[];_hn=96;_hr=40
for j in range(_hr+1):
    t=j/_hr
    for k in range(_hn+1):
        phi=-1.78+3.56*k/_hn
        bottom=225+18*exp(-((abs(phi)-.465)/.186)**2)-31*min(1,abs(sin(phi)))**2.9
        theta=math.acos((bottom-191)/99)*t
        wave=.75*sin(theta)**2*cos(phi*15+theta*1.5)
        x=(103+wave)*sin(theta)*sin(phi)
        y=-(82+wave)*sin(theta)*cos(phi)
        z=191+99*cos(theta)
        _hv.append((x,y,z))
        c=mix(hx('356C8C'),hx('2B2C83'),t**.72)
        _hc.append(c)
for j in range(_hr):
    for k in range(_hn):
        a=j*(_hn+1)+k;b=a+_hn+1
        _hf.append((a,b,b+1,a+1))
_hcap=mesh('continuous organic blue hair underlayer',_hv,_hf,gradient,_hc)
_hsolid=_hcap.modifiers.new('closed thin molded hair edge','SOLIDIFY');_hsolid.thickness=2.4;_hsolid.offset=-1
# Hair swept from the crown, each broad sculpted lock has a rounded cross section.
def lock(name,points,widths,colors):
    ps=cat(points,9);vs=[];fs=[];cs=[];N=16
    for i,p in enumerate(ps):
        t=i/(len(ps)-1);f=t*(len(widths)-1);j=min(int(f),len(widths)-2);w=widths[j]*(1-f+j)+widths[j+1]*(f-j)
        tangent=(ps[min(i+1,len(ps)-1)]-ps[max(0,i-1)]).normalized();across=tangent.cross(Vector((0,-1,0))).normalized()
        if across.length<.01:across=Vector((1,0,0))
        for k in range(N):
            a=2*pi*k/N;pt=p+across*(w*cos(a))+Vector((0,1,0))*(max(1.3,w*.32)*sin(a));vs.append(pt)
            f2=t*(len(colors)-1);j2=min(int(f2),len(colors)-2);c=mix(hx(colors[j2]),hx(colors[j2+1]),f2-j2)
            # Broad molded ridges carry a soft blue highlight beside their
            # darker valleys, without repeating a bright plastic stripe.
            c=mix(c,hx('171F65'),.10*max(0,cos(a*2))**4)
            c=mix(c,hx('7893BB'),.095*max(0,-sin(a))**5);cs.append(c)
        if i:
            for k in range(N):fs.append(((i-1)*N+k,(i-1)*N+(k+1)%N,i*N+(k+1)%N,i*N+k))
    fs.append(tuple(range(N-1,-1,-1)));fs.append(tuple((len(ps)-1)*N+k for k in range(N)))
    return mesh(name,vs,fs,gradient,cs)
# Underlying blue cap exists only where hair grows, leaving the helmet back visible.
for sign in (-1,1):
    for j in range(7):
        rootx=sign*(8+j*6);endx=sign*(62+j*5)
        endz=200-(j%3)*8
        lock(('left' if sign<0 else 'right')+' temple hair lock '+str(j),[(rootx,-14,281-j*.8),(sign*(46+j*4),-43,265-j*2),(sign*(68+j*3),-50+j*2,233),(endx,-44+j*3,endz)], [11,15,13,7],['306B8A','2E419C','292676'])
        if j in (1,3,5):
            tube(('left' if sign<0 else 'right')+' molded side hair division '+str(j),[(sign*(46+j*4),-48,265-j*2),(sign*(68+j*3),-54+j*2,233),(endx,-47+j*3,endz+3)],[.12,.32,.10],violet,8,9)
    for j in range(3):
        lock(('left' if sign<0 else 'right')+' side hair behind ear '+str(j),[(sign*(53+j*8),2,266),(sign*(85+j*3),-3,240),(sign*(93+j),-8,211),(sign*(88+j*2),-13,187-j*4)],[9,12,11,3],['386B8B','30388D','27266F'])
# Square blunt fringe: six broad, gently ridged bangs.
for j in range(6):
    x=-31+j*11.7
    lock('blunt front fringe '+str(j),[(x*.55,-32,281),(x*.86,-58,265),(x,-75,242),(x-1,-78,224+(.5 if j%2 else 0))],[8,11,9.5,7.5],['316E8B','333294','272478'])
    # Delicate incised flow line emphasizes molded strands without spaghetti geometry.
    tube('fringe fine groove '+str(j),[(x-2,-81,226),(x-1,-80,238),(x*.86-1,-65,261)],[.2,.4,.15],violet,7,6)

# Two curved blunt antenna-like horns, teal at their rounded ends.
for s in (-1,1):
    tube(('left' if s<0 else 'right')+' curved teal horn',[(s*32,-4,280),(s*45,-5,292),(s*54,-5,307),(s*52,-4,320)], [7.5,7.2,6.4,5.25],teal,20,12,colors=[hx('2E556F'),hx('568E9A'),hx('659EA3')])
    ell(('left' if s<0 else 'right')+' rounded horn end',(s*52,-4,320),(5.25,5.25,6.1),teal)
# Back crown pin is plainly visible in the reverse photographs.
tube('rear antenna stalk',[(0,45,278),(0,50,299)],[3.2,3],silver,16,6)
ell('silver rear antenna ball',(0,51,304),(12.48,11.04,12.36),silver)

# Oversized headphones: silver support pods and black glossy floating spheres.
for s in (-1,1):
    ob=ell(('left' if s<0 else 'right')+' lilac earpad',(s*89,-2,145),(14,27,33),rim);ob.rotation_euler[1]=s*.24
    tube(('left' if s<0 else 'right')+' earpad stem',[(s*102,-11,144),(s*113,-14,140)],[7,6],black,16,6)
    ell(('left' if s<0 else 'right')+' black headphone globe',(s*123,-14,138),(24,23,25),black,64,40)
    # Recess faces slightly outward and forward, giving the visible dark circular port.
    ell(('left' if s<0 else 'right')+' headphone recessed port',(s*129,-35,142),(7.0,1.8,8),innerblack,32,24)
    tube(('left' if s<0 else 'right')+' port rim',[(s*129+7*cos(k*2*pi/32),-36,142+8*sin(k*2*pi/32)) for k in range(33)],[.8]*33,black,8,2)
    ell(('left' if s<0 else 'right')+' port soft highlight',(s*131,-37,145),(1.5,.45,2.2),shell,20,12)

# Tiny blue butterfly perched outside the left headset; sculpted veined wings.
def wing(name,outline,basecolor):
    center=Vector((-146,-17,162));vs=[center];cs=[hx('69A4C3')];fs=[]
    for p in outline:vs.append(Vector(p));cs.append(hx(basecolor))
    for i in range(len(outline)):fs.append((0,1+i,1+(i+1)%len(outline)))
    ob=mesh(name,vs,fs,gradient,cs)
    sol=ob.modifiers.new('rounded thick resin wing','SOLIDIFY');sol.thickness=2
    be=ob.modifiers.new('soft wing edge','BEVEL');be.width=1.1;be.segments=3
    return ob
wing('butterfly tall upper wing',[(-146,-18,162),(-153,-16,178),(-150,-12,194),(-144,-9,198),(-141,-11,190),(-136,-13,184),(-137,-16,171)],'4B64B4')
wing('butterfly upper outer wing',[(-147,-18,161),(-158,-20,177),(-168,-17,178),(-175,-16,171),(-172,-18,164),(-160,-21,158)],'5368B2')
wing('butterfly lower wing',[(-146,-18,161),(-160,-21,159),(-174,-20,153),(-175,-18,149),(-168,-19,146),(-158,-20,148),(-148,-19,155)],'4259A8')
tube('butterfly contact clasp',[(-138,-17,148),(-144,-20,152),(-148,-22,159)],[4.1,3.4,2.35],teal,14,5)
tube('butterfly body',[(-150,-22,154),(-147,-23,162),(-144,-21,169)],[1.8,2,1],teal,12,6)
for pts in [[(-147,-23,162),(-148,-19,177),(-146,-14,191)],[(-149,-23,160),(-162,-22,169),(-169,-19,171)],[(-150,-23,157),(-161,-22,153),(-171,-21,151)]]:tube('butterfly wing raised vein',pts,[.55,.45,.1],rim,7,5)
for s in (-1,1):tube('butterfly antenna '+str(s),[(-144,-21,169),(-143+s*3,-20,174),(-142+s*4,-19,176)],[.6,.4,.15],teal,8,6)

# Capture the complete attached head before creating the seated body. Rotate the
# fitted face, helmet, earphones and butterfly together without a parent control.
_blue_head=[o for o in bpy.data.objects if o not in _blue_existing_objects]
bpy.context.view_layer.update()
_blue_pivot=Vector((0,-5,178))
_blue_pose=Matrix.Translation(_blue_pivot+Vector((0,0,-4))) @ Matrix.Rotation(math.radians(2.8),4,'Y') @ Matrix.Rotation(math.radians(-6),4,'X') @ Matrix.Translation(-_blue_pivot)
for _ob in _blue_head:_ob.matrix_world=_blue_pose @ _ob.matrix_world

# Seated small body. Back reference shows a glossy black rounded rump.
ell('black seated body and rump',(0,23,34),(34,33,34),black)
ell('neck',(0,0,83),(19,17,24),skin)
ell('small ivory torso mostly behind hands',(0,4,62),(18,15,23),skin)
tube('dark neckline',[(-17,-19,79),(0,-25,75),(17,-19,79)],[2,2,2],black,12,7)
# Short cream upper arms lean inward; long blue mitts brace against the floor.
for s in (-1,1):
    tube(('left' if s<0 else 'right')+' porcelain upper arm',[(s*24,-10,78),(s*24,-23,64),(s*19,-31,48)],[9.3,10.3,9.0],skin,24,9)
    tube(('left' if s<0 else 'right')+' blue forearm',[(s*20,-32,52),(s*22,-38,34),(s*21,-43,13)],[10.2,12,13],blue,24,9,colors=[hx('307E9D'),hx('324A9B'),hx('39308D')])
    ell(('left' if s<0 else 'right')+' braced mitten palm',(s*22,-44,10),(14.0,13,8.5),blue)
    for j in range(4):
        xx=s*(11+j*7)
        ell(('left' if s<0 else 'right')+' individual fingertip '+str(j),(xx,-52-(1 if j in (1,2) else 0),5.5),(4.0,5.6,4.8),blue,28,20)
        ell(('left' if s<0 else 'right')+' little fingernail '+str(j),(xx,-56.5,6.5),(1.65,.5,1.55),iris,20,12)
    ell(('left' if s<0 else 'right')+' thumb',(s*34,-43,12),(5.5,7,6.5),blue)
    # Outward splayed bent legs and soles are visible from both front and rear.
    tube(('left' if s<0 else 'right')+' blue seated leg',[(s*22,19,28),(s*47,8,25),(s*70,-5,25)],[16,17,19],blue,24,10,colors=[hx('284D78'),hx('407BA6'),hx('343C92')])
    ob=ell(('left' if s<0 else 'right')+' large oval boot sole',(s*81,-13,28),(23,13,31),blue,64,40);ob.rotation_euler[1]=s*.37;ob.rotation_euler[2]=s*.14
    # Subtle sole inset and edge are molded details, without invented tread stripes.
    ob=ell(('left' if s<0 else 'right')+' boot front inset',(s*82,-24,28),(18.6,2.8,26.3),blue);ob.rotation_euler[1]=s*.37
    tube(('left' if s<0 else 'right')+' boot rim',[(s*81+20*cos(k*2*pi/48)*cos(.37)+29*sin(k*2*pi/48)*s*sin(.37),-24,28-20*cos(k*2*pi/48)*s*sin(.37)+29*sin(k*2*pi/48)*cos(.37)) for k in range(49)],[.75]*49,iris,8,2)
# All authored geometry stays independently editable; no scene-level controller.
# Put the actual lowest sole vertex on the contact plane, including tilted soles.
bpy.context.view_layer.update()
_blue_objects=[o for o in bpy.data.objects if o not in _blue_existing_objects]
_blue_depsgraph=bpy.context.evaluated_depsgraph_get()
_blue_min=Vector((1e9,1e9,1e9));_blue_max=Vector((-1e9,-1e9,-1e9))
for _ob in _blue_objects:
    _ev=_ob.evaluated_get(_blue_depsgraph);_me=_ev.to_mesh()
    if _me:
        for _v in _me.vertices:
            _p=_ob.matrix_world @ _v.co
            for _a in range(3):
                _blue_min[_a]=min(_blue_min[_a],_p[_a]);_blue_max[_a]=max(_blue_max[_a],_p[_a])
    _ev.to_mesh_clear()
for _ob in _blue_objects:_ob.location.z-=_blue_min.z
# Solve every intended contact independently after the shared ground shift.
# The two soles, eight individually named fingertips and rump are all exact
# mesh contacts. Move their connected nail/palm details by the same small amount.
bpy.context.view_layer.update()
def _blue_floor_of(ob):
    return min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
for _side in ('left','right'):
    _tips=[o for o in _blue_objects if o.name.startswith(P+_side+' individual fingertip ')]
    _hand_delta=-min(_blue_floor_of(o) for o in _tips)
    for _ob in _blue_objects:
        if _ob.name.startswith(P+_side+' ') and any(term in _ob.name for term in ('individual fingertip','little fingernail','braced mitten palm','thumb')):
            _ob.location.z+=_hand_delta
        elif _ob.name==P+_side+' blue forearm':
            for _v in _ob.data.vertices:
                _v.co.z+=_hand_delta*max(0,min(1,(50-_v.co.z)/28))
    bpy.context.view_layer.update()
    for _ob in _tips:_ob.location.z-=_blue_floor_of(_ob)
_contact_objects=[o for o in _blue_objects if 'individual fingertip' in o.name or 'large oval boot sole' in o.name or o.name==P+'black seated body and rump']
bpy.context.view_layer.update()
for _ob in _contact_objects:_ob.location.z-=_blue_floor_of(_ob)
bpy.context.view_layer.update()
print('BLUE contact minima:',{o.name:round(_blue_floor_of(o),6) for o in _contact_objects})
print('BLUE actual bounds:',tuple(round(v,3) for v in (_blue_min.x,_blue_min.y,0)),tuple(round(v,3) for v in (_blue_max.x,_blue_max.y,_blue_max.z-_blue_min.z)))
