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
wine=mat('Dark burgundy lacquer','841328',.41,.13)
edge=mat('Carmine bevel','A21B34',.4,.17)
ruby=mat('Vermilion shoulder','94172E',.37,.18)
petal=mat('Cranberry silk','751428',.37,.18)
dark=mat('Shadow lining','460E1D',.43,.07)
satin=mat('Graphite satin','1E1D21',.44,.12)
ink=mat('Raised ink','651B29',.44,.22)
printred=mat('Brick red print','811D30',.46,.22)
piping=mat('Gunmetal brocade','4B454D',.31,.54)
ebony=mat('Obsidian','14141A',.34,.23)
# Custom angular letter mark. Coordinates along and down the flared sleeve.
def rog(stamp):
    for poly in [
        [(0,0),(.248,0),(.322,.23),(.218,.54),(.33,1),(.193,1),(.085,.45),(.171,.45),(.21,.255),(.19,.19),(.082,.19),(.082,.75),(0,1)],
        [(.352,0),(.579,0),(.65,.21),(.65,.83),(.587,1),(.352,1),(.309,.83),(.309,.21),(.383,.24),(.398,.77),(.53,.77),(.555,.69),(.555,.24),(.527,.21),(.399,.21),(.383,.24),(.309,.21)],
        [(.696,0),(.981,0),(.916,.2),(.766,.2),(.75,.25),(.75,.71),(.778,.79),(.91,.79),(.91,.62),(.829,.62),(.799,.43),(1,.43),(1,1),(.71,1),(.656,.8),(.656,.2)]]:
        stamp(poly)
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
    so.thickness=thickness;so.offset=0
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
        [(3,1,-3),(23,-17,57),(74,3,38),(113,25,39)],
        [(8,8,-8),(38,16,-13),(61,27,-21),(82,38,2)],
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
            v.append(a.lerp(b,t)+(U*cos(g)+W*sin(g))*(r*(1+.115*sin(5*g+t)+.07*cos(2*g)))-V((0,1,8*t)))
            k=(j+1)%36
            if i:faces.append(((i-1)*36+j,(i-1)*36+k,i*36+k,i*36+j))
    o=geo('Fluted upper sleeve',v,faces,wine,True)
    m=o.modifiers.new('Cuff thickness','SOLIDIFY');m.thickness=4
    stroke('Cuff lip',v[-72:-36],edge,1.7,True)
def surface_normal(f,u,v):
    eps=.0002
    du=f(u+eps,v)-f(u-eps,v)
    dv=f(u,v+eps)-f(u,v-eps)
    n=dv.cross(du).normalized()
    if n.y>0:n=-n
    return n
def sleeve(s):
    if s<0:
        # Left, outer and inner edge. Fold reaching the high point of the resting wrist.
        L=[(-182,-20,649),(-219, -33,546),(-243,-30,444),(-350,-1,384)]
        R=[(-123,-56,617),(-93,-31,510),(-110,27,427),(-169,64,334)]
        low=108
    else:
        L=[(113,-17,691),(82,-21,555),(164,38,481),(194,85,414)]
        R=[(171,-38,735),(248,-40,666),(288,4,517),(360,57,351)]
        low=4
    def front(u,t):
        pos=cubic(L,t).lerp(cubic(R,t),u)
        # Curved relief, several long ridges and extra material over the arm.
        pos.y-= (22+16*t)*sin(pi*u)+(6+10*t)*sin(4*pi*u+.27*t)*sin(pi*u)
        pos.y-= 7*sin(8*pi*u+.32)*sin(pi*u)**2
        pos.z+= (16-(7*t))*sin(pi*u)*(1-t)**3
        pos.z-=low*sin(u*pi)**2*t**3
        pos.z+= 9*cos(2*pi*u+.12)*t*t
        pos.x+= 12*s*sin(t*pi)*sin(u*pi+.6)
        pos.y-= 14*(1-t)**2
        if s<0:pos.x-=21*t*t*sin(pi*u)
        return pos
    def back(u,t):
        a=1-u
        p=front(a,t)
        p.y+=54*(1-t)+60*t+24*sin(pi*a)*(.7+t)
        p.z+=7*sin(2*pi*a)-11*t**2
        p.x+=s*24*t**2
        return p
    patchmesh('Noir | front sleeve',front,44,42,satin,dark,4.1,1.05)
    patchmesh('Noir | sleeve reverse',back,38,36,satin,dark,4.4,.95)
    # Folded over the arm. Shaded pleat on reverse and a partially open pointed hem.
    def bridge(u,t):
        q=front(u,0).lerp(back(1-u,0),t)
        q.z+=19*sin(pi*t)
        q.y-=5*sin(2*pi*t)
        return q
    patchmesh('Sleeve | folded over arm',bridge,22,13,satin,dark,4.2,1)
    for a in (0,1):
        def wall(v,t):
            if not a:v=1-v
            pt=front(a,t).lerp(back(1-a,t),v)
            pt.x+=(1 if a else -1)*16*sin(pi*v)*sin(1.25*pi*t)
            pt.z-=sin(pi*v)*min(t**4*38,36)
            return pt
        patchmesh('Sleeve | folded seam',wall,10,34,satin if ((s<0)==bool(a)) else dark,petal,3.9,.8)
    surface=front
    def surf(u,t,offset=2.75):
        n=surface_normal(surface,u,t)
        return surface(u,t)+n*(offset if surface==front else -offset)
    def rule(points,width=1.2,m=ink):
        out=[]
        for p,q in zip(points,points[1:]):
            seg=max(2,int(40*abs(q[1]-p[1])+48*abs(q[0]-p[0])))
            for k in range(seg):
                a=k/seg
                out.append(surf(p[0]*(1-a)+q[0]*a,p[1]*(1-a)+q[1]*a))
        out.append(surf(*points[-1]))
        stroke('Lacquer | tracery',out,m,width)
    for surface,flip in [(front,False),(front,True),(back,False),(back,True)]:
        def label(line,t=1.16,m=ink):
            rule([((1-u if flip else u),v) for u,v in line],t,m)
        label([(.035,.02),(.035,.985)],.86,piping)
        label([(.08,.12),(.21,.225),(.205,.29),(.26,.335),(.26,.61),(.21,.64),(.21,.785),(.09,.843)],1.45)
        label([(.30,.047),(.302,.16),(.38,.188),(.38,.252),(.46,.297),(.46,.44),(.41,.467),(.41,.69),(.47,.718),(.47,.787)],1.23)
        label([(.15,.09),(.18,.16),(.32,.213),(.32,.265),(.38,.297)],.74)
        label([(.475,.164),(.355,.233),(.49,.313)],1.15)
        label([(.25,.75),(.34,.805),(.12,.805),(.12,.868)],1.16)
        label([(.275,.619),(.33,.65),(.33,.679)],.84)
    # Inset the monogram into a dense regular grid following the folds.
    from mathutils.geometry import tessellate_polygon
    def stamp(poly):
        coords=[V((p[0],p[1],0)) for p in poly]
        ids=tessellate_polygon([coords])
        v=[];f=[]
        def pos(p):
            u=.105+.79*p.x
            t=.801+.092*p.y
            if s<0:
                a= u if surface==front else 1-u
                t=.788+.092*p.y-.116*sin(pi*a)**2
            return surf(u,t,3.18)
        def tri(a,b,c,level):
            if level:
                ab=(a+b)*.5;bc=(b+c)*.5;ca=(a+c)*.5
                for l,m,n in [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]:
                    tri(l,m,n,level-1)
            else:
                k=len(v)
                v.extend([pos(a),pos(b),pos(c)])
                f.append((k,k+2,k+1))
        for a,b,c in ids:
            if isinstance(a,int):a,b,c=coords[a],coords[b],coords[c]
            tri(a,b,c,3)
        geo('Sleeve | ROG embroidery',v,f,printred)
    for surface in (front,back):rog(stamp)
    # Deep garnet back lining, visible especially in the trailing corners.
    def lining(u,t):
        q=back(u,t)
        q.y-=4
        q.z-=29*(t**4)*sin(pi*u)
        q.x+=s*16*t**3
        return q
    patchmesh('Sleeve | pointed lining',lining,23,24,dark,petal,2)
def pennant(sign):
    if sign<0:
        outer=[(-13,49,742),(-175,184,528),(-577,284,375),(-467,380,51)]
        inner=[(-13,51,737),(-81,147,498),(-250,262,216),(-438,335,102)]
    else:
        outer=[(17,49,744),(124,186,553),(398,306,518),(418,354,148)]
        inner=[(17,51,737),(57,149,483),(252,259,326),(391,340,196)]
    # Sculpted two-pronged trailing ribbons. Each has a bright edge and wine underside.
    for index,pts in enumerate([outer,inner]):
        count=56
        v=[];f=[]
        for i in range(count+1):
            t=i/count
            c=cubic(pts,t)
            tangent=(cubic(pts,t+.001)-cubic(pts,t-.001)).normalized()
            normal=V((.08*sign+sign*.43*sin(t*pi),.98,.06+.28*cos(t*pi))).normalized()
            lateral=normal.cross(tangent).normalized()
            normal=tangent.cross(lateral).normalized()
            r=(10.5+11*sin(t*pi)**1.8+7*t**3)*(.82 if index else 1)
            r*=max(.04,(1-t**4)**.59)
            if index:r+=max(0,1-abs(t-.646)/.143)**1.3*6
            h=3.25*(1-.75*t**4)
            for a,b in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                v.append(c+a*lateral*r+b*normal*h)
            if i:
                for j in range(4):
                    p=(i-1)*4+j;q=(i-1)*4+(j+1)%4
                    f.append((p,q,q+4,p+4))
        f.extend([(3,2,1,0),tuple(range(count*4,count*4+4))])
        if index:
            def on(t):return cubic(pts,t)
            # Short tapered fin cut into the inside blade.
            tri=[on(.55),on(.738),on(.55)+V((sign*29,16,81))]
            fin=[tuple(p+V((0,d,0))) for d in (-2.4,2.4) for p in tri]
            geo('V-tail | inset dart',fin,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],wine,False,.7)
        o=geo('V-tail | '+('long' if index==0 else 'short'),v,f,wine,False,1.25)
        o.data.materials.append(edge)
        o.data.materials.append(petal)
        for j,p in enumerate(o.data.polygons):
            p.material_index=1 if j%4 in (1,3) else (2 if j%4==2 else 0)
            p.use_smooth=True
for s in [-1,1]:
    shoulder(s);sleeve(s);pennant(s)
