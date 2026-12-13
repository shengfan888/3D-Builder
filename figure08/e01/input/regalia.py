"""Physical trim for the four-view study. Dimensions in station units."""
import bpy, math
from math import cos,sin,pi,sqrt
from mathutils import Vector as V
def mat(name,h,rough=.4,metal=0):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    c=tuple(s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4 for s in c)+(1,)
    m=bpy.data.materials.new('Atria | '+name)
    m.diffuse_color=c
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',c),('Metallic',metal),('Roughness',rough)]:
        shader.inputs[key].default_value=value
    return m
def geo(name,vs,fs,mat,smooth=False,bevel=0):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    mesh.materials.append(mat)
    if smooth:
        mesh.polygons.foreach_set('use_smooth',[True]*len(fs))
    if bevel:
        b=o.modifiers.new('Rolled edge','BEVEL')
        b.width=bevel
        b.segments=3
        b.harden_normals=True
        n=o.modifiers.new('Highlight control','WEIGHTED_NORMAL')
        n.keep_sharp=True
    return o
def cubic(pts,u):
    a,b,c,d=[V(p) for p in pts]
    return a*(1-u)**3+3*b*u*(1-u)**2+3*c*u*u*(1-u)+d*u**3
def stroke(name,pts,m,w,cyc=False,n=1):
    cur=bpy.data.curves.new(name,'CURVE')
    cur.dimensions='3D'
    cur.bevel_depth=w
    cur.bevel_resolution=n
    cur.resolution_u=8
    cur.use_fill_caps=True
    s=cur.splines.new('POLY')
    s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts):p.co=(*q,1)
    s.use_cyclic_u=cyc
    ob=bpy.data.objects.new(name,cur)
    bpy.context.collection.objects.link(ob)
    cur.materials.append(m)
    return ob
wine=mat('Dark burgundy lacquer','730D22',.52,.06)
edge=mat('Carmine bevel','A21B34',.4,.17)
ruby=mat('Vermilion shoulder','801A31',.42,.13)
petal=mat('Cranberry silk','701126',.47,.11)
for m in (wine,petal):
    m.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.265
dark=mat('Shadow lining','460E1D',.43,.07)
satin=mat('Graphite satin','211F24',.49,.095)
ink=mat('Printed ink','5E1929',.48,.13)
printred=mat('Brick red print','771E2B',.51,.11)
piping=mat('Gunmetal brocade','4B454D',.31,.54)
ebony=mat('Obsidian','14141A',.34,.23)
# Custom angular letter mark. Coordinates along and down the flared sleeve.
def rog(stamp):
    # Open strokes avoid the repeated vertices of a hole bridged to the outside contour.
    for poly in [
        [(0,0),(.218,0),(.302,.18),(.214,.51),(.34,1),(.207,1),(.092,.42),(.177,.42),(.212,.205),(.079,.205),(.079,.76),(0,1)],
        [(.311,.16),(.352,0),(.579,0),(.647,.18),(.647,.5),(.555,.5),(.555,.25),(.531,.20),(.413,.20),(.393,.25),(.393,.5),(.311,.5)],
        [(.311,.5),(.393,.5),(.393,.74),(.422,.8),(.533,.8),(.555,.74),(.555,.5),(.647,.5),(.647,.80),(.584,1),(.37,1),(.311,.82)],
        [(.703,0),(.994,0),(.93,.2),(.772,.2),(.751,.25),(.751,.72),(.782,.79),(.912,.79),(.912,.61),(.83,.61),(.807,.415),(1,.415),(1,1),(.722,1),(.663,.82),(.663,.20)]
    ]:stamp(poly)
def patchmesh(label,fun,nu,nv,m,under,thickness=3,hem=0):
    pts=[fun(a/nu,b/nv) for b in range(nv+1) for a in range(nu+1)]
    faces=[]
    for b in range(nv):
        for a in range(nu):
            i=b*(nu+1)+a
            faces.append((i,i+nu+1,i+nu+2,i+1))
    o=geo(label,pts,faces,m,True)
    o.data.materials.append(under)
    so=o.modifiers.new('Fabric thickness','SOLIDIFY')
    so.thickness=thickness;so.offset=-1 if label.startswith('Noir') else 0
    so.material_offset=1
    if hem:
        be=o.modifiers.new('Rounded seam','BEVEL')
        be.width=hem;be.segments=2;be.angle_limit=.75
    return o

def shoulder(sign):
    a=V((-78,5,735) if sign<0 else (55,0,740))
    b=V((-181,-10,640) if sign<0 else (126,-15,680))
    pivot=a+V((sign*2,2,-4))
    # Hollow, folded, pointed loop returns to the clasp in front of the upper arm.
    panes=[
        [(3,1,-3),(23,-17,44),(74,3,43),(109 if sign<0 else 72,25,32 if sign<0 else 53)],
        [(8,8,-8),(34,10,-14),(57,19,-22),(80 if sign<0 else 59,26,-3)],
        [(4,-7,-13),(30,-38,-35),(88,-59,-53),(95,-47,-65)],
        [(4,2,-9),(47,2,-26),(60,-9,-90),(52,-6,-107)]]
    def p(l,t):
        q=cubic(panes[l],t)
        return V((q.x*sign,q.y,q.z))+pivot
    for level in (0,2):
        def pet(u,t):
            if sign<0:u=1-u
            pos=p(level,t).lerp(p(level+1,t),u)
            pos+=V((0,-(10 if level==0 else 15)*sin(u*pi)*sin(t*pi*.85),0))
            pos+=V((0,4*sin(2*pi*u)*sin(pi*t),3*cos(pi*u)*sin(pi*t)))
            return pos
        def reverse(u,t):return pet(1-u,t)
        f=reverse if sign>0 else pet
        patchmesh('Shoulder | pointed bow',f,13,18,ruby,petal,6,1.4)
        def ret(u,t):
            q=f(1-u,t)
            q.y+=sin(t*pi)*28+3
            return q
        patchmesh('Shoulder | underside',ret,10,15,petal,dark,4,1)
        stroke('Edge | shoulder', [f(0,i/23) for i in range(24)],wine,1.65)
    pts=[a+V((0,-2,21)),a+V((sign*11,-25,5)),a+V((sign*7,-29,-10)),a+V((0,-19,-27))]
    stroke('Knot | upper red binding',[cubic(pts,i/18) for i in range(19)],wine,8,n=3)
    # A sculpted flared cuff wraps the upper arm.
    T=(b-a).normalized();U=T.cross(V((0,1,0))).normalized(); W=T.cross(U)
    rings=[(.12,20),(.21,22),(.34,30),(.56,40),(.73,43),(.80,37),(.83,25)]
    v=[];faces=[]
    for i,(t,r) in enumerate(rings):
        for j in range(36):
            g=2*pi*j/36
            v.append(a.lerp(b,t)+(U*cos(g)+W*sin(g))*(r*(.91+.075*sin(5*g+t)+.035*cos(2*g)))-V((0,1,8*t)))
            k=(j+1)%36
            if i:faces.append(((i-1)*36+j,(i-1)*36+k,i*36+k,i*36+j))
    o=geo('Fluted upper sleeve',v,faces,wine,True)
    m=o.modifiers.new('Cuff thickness','SOLIDIFY');m.thickness=4
    stroke('Cuff lip',v[-72:-36],edge,1.7,True)

def sleeve(s):
    if s<0:
        L=[(-181,-25,651),(-192,-43,538),(-263,-16,445),(-356,3,390)]
        M=[(-158,-69,648),(-204,-80,485),(-231,-64,390),(-309,21,218)]
        R=[(-122,-47,621),(-108,-16,527),(-115,31,400),(-174,49,333)]
        f=.535
    else:
        L=[(108,-32,702),(106,-47,610),(123,-7,482),(176,-7,429)]
        M=[(137,-63,716),(173,-75,577),(213,-40,506),(292,26,406)]
        R=[(171,-37,731),(224,-26,646),(282,33,485),(380,57,369)]
        f=.58
    def front(u,t):
        p0,pm,p1=cubic(L,t),cubic(M,t),cubic(R,t)
        crease=(1-min(1,abs(u-f)/(f if u<f else 1-f)))
        q=p0.lerp(p1,u)+(pm-p0.lerp(p1,f))*crease
        q.y-=sin(pi*u)*((7+3*t)*sin(pi*(4*u+.1-t*.09))+3.7*sin(9*pi*u+.3+t*.38))
        q.z+=12*sin(pi*u)*(1-t)**3
        q.z+=4.5*math.sin(2*pi*u)*t**3
        q.x+=7*s*sin(t*pi)*sin(pi*u+.2)
        return q
    def back(v,t):
        u=1-v
        p=front(u,t)
        p.y+=50+27*sin(pi*u)+t*(15+16*sin(pi*2*u+.2))
        p.z+=8*sin(2*pi*u)-12*t**2+12*sin(t*pi)
        p.x+=s*(16+16*sin(2*pi*u+.6))*t*t
        if s<0:
            p.x-=20*t*t*u
            p.z+=27*t**3*max(0,1-abs(u-f)/.5)
        else:
            p.z+=36*t**3*u
        return p
    nu,nv=56,56
    patchmesh('Noir | front sleeve',front,nu,nv,satin,dark,3.8,.72)
    patchmesh('Noir | sleeve reverse',back,nu,nv,satin,dark,3.8,.72)
    def bridge(u,t):
        q=front(u,0).lerp(back(1-u,0),t)
        q.z+=15*sin(pi*t);q.y-=4*sin(2*pi*t)
        return q
    patchmesh('Sleeve | folded over arm',bridge,28,16,satin,dark,4,1)
    for a in (0,1):
        def wall(v,t):
            if not a:v=1-v
            pt=front(a,t).lerp(back(1-a,t),v)
            pt.x+=(1 if a else -1)*(11+5*t)*sin(pi*v)*sin(1.32*pi*t)
            pt.z-=sin(pi*v)*min(t**4*25,24)
            return pt
        patchmesh('Sleeve | folded seam',wall,12,42,dark if ((s<0)==bool(a)) else wine,petal,3.6,.8)
    def lining(u,t):
        q=back(u,t)
        q.y-=5+14*t*t*sin(pi*u)
        q.z-=27*(t**4)*sin(pi*u)
        q.x+=s*(16+5*sin(pi*u))*t**3
        return q
    patchmesh('Sleeve | turned lining',lining,32,40,dark,petal,2.7,.65)
    # Markings use barycentric interpolation on the cloth triangles, with no cylindrical cords.
    from mathutils.geometry import tessellate_polygon
    for surface in (front,back):
        grid=[[surface(i/nu,j/nv) for i in range(nu+1)] for j in range(nv+1)]
        def surf(u,t,d=.47):
            x=min(.99999,max(.0001,u))*nu;y=min(.99999,max(.0001,t))*nv
            i=int(x);j=int(y);x-=i;y-=j
            a,b,c,e=grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]
            if x>y:xyz=a+(b-a)*x+(c-b)*y
            else:xyz=a+(e-a)*y+(c-e)*x
            dx=b.lerp(c,y)-a.lerp(e,y)
            dy=e.lerp(c,x)-a.lerp(b,x)
            return xyz+dy.cross(dx).normalized()*d
        def tape(way,width,m):
            vs=[];fs=[];prev=None
            for p,q in zip(way,way[1:]):
                p=V(p);q=V(q);delta=q-p
                step=math.ceil(max(abs(delta[0])*130,abs(delta[1])*160))+1
                for k in range(step+1):
                    uv=p.lerp(q,k/step);u,t=uv
                    forward=surf(*(uv+delta*.003))-surf(*(uv-delta*.003))
                    normal=(surf(u,t,.9)-surf(u,t,0)).normalized()
                    across=forward.cross(normal).normalized()*width*.5
                    pos=surf(u,t,.58)
                    a=len(vs);vs.extend((pos-across,pos+across))
                    if prev is not None:fs.append((prev,prev+1,a+1,a))
                    prev=a
            geo('Lacquer | fine flat print',vs,fs,m,True)
        for flip in (False, True):
            def label(line,w=1.75,m=ink):
                tape([((1-u if flip else u),t) for u,t in line],w,m)
            label([(.036,.046),(.036,.966)],.82,piping)
            label([(.09,.113),(.17,.21),(.168,.27),(.23,.335),(.23,.612),(.19,.637),(.19,.748),(.09,.817)],2.15)
            label([(.26,.051),(.27,.165),(.34,.195),(.34,.25),(.426,.305),(.426,.455),(.392,.485),(.392,.675),(.446,.706),(.446,.779)],1.85)
            label([(.13,.075),(.18,.157),(.28,.19),(.28,.241),(.35,.282)],.95)
            label([(.455,.16),(.35,.23),(.47,.307)],1.6)
            label([(.244,.767),(.322,.799),(.12,.799),(.12,.88)],1.53)
            label([(.257,.60),(.333,.632),(.333,.678)],1.17)
        verts=[];faces=[]
        def place(q):
            x,y=q[0],q[1]
            if s<0 and surface==front:
                u=.046+.448*x
                t=.818+.113*y+.03*x
            elif s<0:
                u=.084+.433*x
                t=.81+.099*y+.014*x
            else:
                u=.058+.768*x
                t=.804+.095*y-.01*x
            return surf(u,t,1.08)
        def tri(a,b,c,i):
            if i:
                p=(a+b)/2;q=(b+c)/2;r=(c+a)/2
                for k in [(a,p,r),(p,b,q),(q,c,r),(r,p,q)]:tri(*k,i-1)
            else:
                j=len(verts);verts.extend([place(a),place(b),place(c)])
                faces.append((j,j+2,j+1))
        def stamp(poly):
            pts=[V((*p,0)) for p in poly]
            for a,b,c in tessellate_polygon([pts]):
                if isinstance(a,int):a,b,c=pts[a],pts[b],pts[c]
                tri(a,b,c,3)
        rog(stamp)
        geo('Sleeve | printed mark',verts,faces,printred,True)

def pennant(s):
    # The endpoint choices are triangulated against the four reference views.
    if s<0:
        outside=[(-14,42,746),(-209,154,462),(-538,169,346),(-462,204,56)]
        inside=[(-9,49,739),(-105,124,464),(-314,181,204),(-442,210,111)]
    else:
        outside=[(12,42,746),(145,152,533),(443,183,491),(461,219,150)]
        inside=[(8,49,739),(104,102,461),(288,162,278),(436,205,201)]
    for idx,pts in enumerate([outside,inside]):
        # A continuous silhouette on each taper. A recurved tip replaces the separate triangle.
        K=72;v=[];f=[]
        for j in range(K+1):
            t=j/K
            pos=cubic(pts,t)
            tan=(cubic(pts,t+.0002)-cubic(pts,t-.0002)).normalized()
            vnormal=V((s*(.08+.31*sin(t*pi)),.94,.03+.21*cos(t*pi))).normalized()
            widthDir=vnormal.cross(tan).normalized()
            normal=tan.cross(widthDir).normalized()
            width=(10.6+10.7*sin(t*pi)**1.3+7*t**2)*(.8 if idx else 1)
            width*=max(.028,(1-t**4)**.73)
            h=3.35*(1-.75*t**4)
            if idx:
                width*=1+.14*math.exp(-((t-.63)/.105)**2)
            for a,b in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                v.append(pos+widthDir*width*a+normal*h*b)
            if j:
                for a in range(4):
                    p=(j-1)*4+a;q=(j-1)*4+(a+1)%4;f.append((p,q,q+4,p+4))
        f.extend([(3,2,1,0),tuple(range(K*4,K*4+4))])
        o=geo('V-tail | '+('short' if idx else 'long'),v,f,wine,False,.98)
        o.data.materials.append(edge)
        o.data.materials.append(petal)
        for j,p in enumerate(o.data.polygons):
            p.material_index=1 if j%4 in (1,3) else (2 if j%4==2 else 0)
        # Narrow inner return is fused visually at the center of the band.
        if idx:
            base=cubic(pts,.682);q=cubic(pts,.585)
            tip=q+V((s*33,-8,79))
            def spur(u,t):
                c=cubic([base,base.lerp(tip,.29)+V((s*17,-3,1)),q.lerp(tip,.46),tip],t)
                return c+V((s*(u-.5)*(1-t)**.86*19,(u-.5)*(1-t)*3,(u-.5)*(1-t)*(-5)))
            patchmesh('V-tail | return',spur,5,32,wine,petal,3.25,.42)
for s in [-1,1]:
    shoulder(s);sleeve(s);pennant(s)

