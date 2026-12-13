"""Photo-derived central cat-eared armored heroine; Blender 4.5.
Pixel-scale geometry. Front is -Y. Does not clear scene or save/render.
"""
import bpy, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from math import sin, cos, pi

COL = bpy.data.collections.new('HERO | sculpted figure')
bpy.context.scene.collection.children.link(COL)

def srgb(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4

def mat(name, color, metal=0, rough=.35):
    m=bpy.data.materials.new('HERO '+name); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    c=tuple(srgb(v) for v in color[:3])+(1,)
    p.inputs['Base Color'].default_value=c
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    m.diffuse_color=c
    return m

skin=mat('warm porcelain',(.865,.755,.631),0,.43)
skinlight=mat('face highlights',(.889,.77,.655),0,.44)
blush=mat('soft rose',(.70,.40,.36),0,.53)
mouthmat=mat('lip shadow',(.40,.24,.23),0,.5)
hair=mat('blue black hair',(.062,.067,.073),.06,.46)
hairhi=mat('hair satin ridges',(.084,.091,.098),.08,.44)
hairdark=mat('hair incisions',(.028,.032,.04),0,.48)
black=mat('obsidian lacquer',(.057,.064,.067),.28,.34)
cloth=mat('black flex fabric',(.065,.067,.072),.05,.45)
armor=mat('graphite armor',(.16,.18,.185),.65,.27)
edge=mat('steel bevels',(.30,.33,.32),.75,.25)
red=mat('oxblood leather',(.40,.055,.105),.12,.32)
redhi=mat('crimson inlays',(.53,.085,.14),.24,.30)
ivory=mat('eye ivory',(.89,.83,.73),0,.46)
iris=mat('garnet iris',(.40,.075,.09),0,.48)
irislight=mat('iris ember',(.60,.19,.15),0,.48)
ink=mat('eyelashes',(.035,.019,.025),0,.55)
white=mat('eye glints',(.99,.98,.93),0,.16)
gold=mat('warm metal fasteners',(.65,.58,.43),.7,.28)

def link(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    COL.objects.link(o); return o

def mesh(name,verts,faces,material,smooth=True,sub=0):
    m=bpy.data.meshes.new(name); m.from_pydata(verts,[],faces); m.update()
    o=bpy.data.objects.new('HERO '+name,m); COL.objects.link(o)
    if material:o.data.materials.append(material)
    for p in m.polygons:p.use_smooth=smooth
    if sub:
        s=o.modifiers.new('Sculpt surface','SUBSURF');s.levels=sub;s.render_levels=sub
    return o

def bevel(o,w=1.2,n=3):
    b=o.modifiers.new('Soft manufactured edges','BEVEL');b.width=w;b.segments=n
    return o

def uv(name,loc,scale,material,rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=loc)
    o=link(bpy.context.object);o.name='HERO '+name;o.scale=scale
    if rot is not None:o.rotation_euler=rot
    o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return o

def catmull(data, steps=6):
    out=[]
    for i in range(len(data)-1):
        p0=data[max(i-1,0)];p1=data[i];p2=data[i+1];p3=data[min(i+2,len(data)-1)]
        for k in range(steps):
            t=k/steps
            out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t) for a,b,c,d in zip(p0,p1,p2,p3)))
    out.append(tuple(data[-1]));return out

def tube(name,points,radii,material,sides=16,steps=5):
    # radii may be scalar or (width,depth). Fixed transported section keeps limbs smooth.
    dat=[]
    for p,r in zip(points,radii):
        rr=(r,r) if isinstance(r,(int,float)) else r
        dat.append(tuple(p)+tuple(rr))
    a=catmull(dat,steps);vs=[];fs=[]
    prev=None
    for i,row in enumerate(a):
        p=Vector(row[:3]);q=Vector(a[min(i+1,len(a)-1)][:3])-Vector(a[max(i-1,0)][:3]);q.normalize()
        seed=Vector((0,1,0))
        if abs(q.dot(seed))>.93:seed=Vector((1,0,0))
        u=q.cross(seed).normalized();v=q.cross(u).normalized()
        if prev is not None and u.dot(prev)<0:u=-u;v=-v
        prev=u
        for j in range(sides):
            ang=2*pi*j/sides;vs.append(tuple(p+u*(max(.05,row[3])*cos(ang))+v*(max(.05,row[4])*sin(ang))))
    for i in range(len(a)-1):
        for j in range(sides):fs.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
    fs+=[tuple(reversed(range(sides))),tuple((len(a)-1)*sides+j for j in range(sides))]
    return mesh(name,vs,fs,material)

def stroke(name,points,r,material):return tube(name,points,[r]*len(points),material,10,5)

def loft(name,rings,material,n=48,sub=1):
    # rings: cx,cy,z,rx,ry
    vs=[];fs=[]
    for cx,cy,z,rx,ry in rings:
        for j in range(n):
            a=j*2*pi/n;vs.append((cx+rx*cos(a),cy+ry*sin(a),z))
    for k in range(len(rings)-1):
        for j in range(n):fs.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
    fs.extend([tuple(reversed(range(n))),tuple((len(rings)-1)*n+j for j in range(n))])
    return mesh(name,vs,fs,material,True,sub)

def panel(name,poly,material,thick=2.5,bw=1):
    # outward visible panel; thickness along +Y
    poly=list(poly)
    if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[0])).y>0:
        poly.reverse()
    vs=[tuple(v) for v in poly]+[(x,y+thick,z) for x,y,z in poly]
    n=len(poly);fs=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    fs.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return bevel(mesh(name,vs,fs,material,False),bw,3)

def curved_plate(name,poly,material):
    poly=list(poly)
    if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[0])).y>0:poly.reverse()
    center=sum((Vector(p) for p in poly),Vector())/len(poly);center.y-=4.3
    n=len(poly);vs=poly+[tuple(center)]
    for x,y,z in poly:
        p=core_surface.find_nearest(Vector((x,y,z)))[0]
        vs.append((x*.42+.58*p.x,max(y+3.5,p.y+6.8),z))
    fs=[(i,(i+1)%n,n) for i in range(n)]
    fs.append(tuple(reversed(range(n+1,2*n+1))))
    fs.extend((i,n+1+i,n+1+(i+1)%n,(i+1)%n) for i in range(n))
    ob=bevel(mesh(name,vs,fs,material,True),1.1,3)
    ob.modifiers[-1].limit_method='ANGLE'
    return ob

# Graceful asymmetrical torso, narrow waist and shallow arched back.
loft('corset continuous body',[(17,12,561,43,28),(17,12,574,58,35),(15,9,600,47,31),(12,7,620,40,29),(6,3,647,42,32),(-2,1,675,50,35),(-7,3,704,62,39),(-10,6,726,68,32),(-12,9,741,54,25),(-18,10,750,27,21)],cloth)
loft('upper bare neck', [(-25,7,742,19,18),(-28,6,751,20,18),(-34,7,768,16,16),(-44,9,796,17,17)],skin,40,1)
loft('standing collar', [(-26,7,747,24,22),(-27,7,752,25,23),(-30,6,767,22,20),(-30,6,771,22,20)],black,48,1)
stroke('collar silver rim',[(-50,-5,768),(-38,-15,772),(-22,-15,772),(-9,-6,767)],1.4,edge)
uv('collar front rivet',(-25,-16,760),(3,1.6,2.2),gold)
def evaluated_surface(name):
    bpy.context.view_layer.update()
    ev=bpy.data.objects['HERO '+name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh()
    bvh=BVHTree.FromPolygons([tuple(ev.matrix_world@v.co) for v in me.vertices],[tuple(f.vertices) for f in me.polygons])
    ev.to_mesh_clear()
    return bvh
core_surface=evaluated_surface('corset continuous body')
def conform(name,surface,points,r,m):
    trace=[]
    for q in catmull(points,7):
        q=Vector(q)
        p,n,_,_=surface.find_nearest(q)
        if trace and (Vector(trace[-1])-p).length<.05:continue
        if (q-p).dot(n)<0:n=-n
        trace.append(tuple(p+n*(r*.12)))
    tube(name,trace,[r]*len(trace),m,10,1)
# Curved chest cuirass halves. Elliptic lofting integrates pointed underside.
loft('left sculpted cuirass',[(-40,-11,683,20,15),(-42,-18,690,29,22),(-42,-23,707,35,29),(-40,-22,724,35,29),(-37,-16,741,25,22),(-33,-10,749,9,9)],black,48,2)
loft('right sculpted cuirass',[(22,-10,688,19,15),(23,-17,696,28,23),(24,-21,713,34,29),(25,-19,732,32,28),(21,-14,747,22,20),(14,-8,753,8,8)],black,48,2)
left_surface=evaluated_surface('left sculpted cuirass')
right_surface=evaluated_surface('right sculpted cuirass')
conform('cuirass layered lower left',left_surface,[(-67,-31,699),(-50,-43,688),(-30,-45,687),(-13,-37,697)],1.25,armor)
conform('cuirass layered lower right',right_surface,[(0,-36,701),(17,-44,695),(36,-40,697),(51,-30,711)],1.25,armor)
conform('left breast crimson piping',left_surface,[(-73,-24,718),(-70,-35,735),(-52,-41,746),(-33,-36,746)],1.4,red)
conform('right breast crimson piping',right_surface,[(8,-33,749),(28,-39,749),(46,-34,741),(55,-25,725)],1.2,red)
# Pale central diamond gaps are visible between segmented abdominal plates.
panel('sternum inset',[(-2,-36,699),(10,-37,696),(8,-37,683),(1,-37,682),(-5,-36,691)],gold,3,1)
panel('navel inset',[(3,-32,664),(12,-33,665),(16,-31,652),(8,-32,649),(0,-32,655)],gold,3,1)
for name,poly in [
 ('upper left rib',[(-49,-35,692),(-25,-43,706),(-9,-43,700),(-14,-44,685),(-37,-39,676),(-55,-29,679)]),
 ('upper right rib',[(12,-43,701),(34,-41,706),(51,-31,695),(52,-30,679),(30,-38,677),(17,-43,686)]),
 ('middle left rib',[(-40,-37,673),(-15,-43,682),(-5,-39,673),(-9,-39,657),(-29,-34,648),(-45,-28,657)]),
 ('middle right rib',[(18,-39,683),(36,-36,676),(46,-27,662),(35,-31,650),(21,-37,655),(14,-39,669)]),
 ('lower abdomen',[(-25,-33,644),(-5,-37,654),(10,-36,641),(29,-32,650),(42,-23,636),(27,-29,621),(-3,-31,619),(-25,-26,632)]),
 ('waist shield',[(-22,-28,627),(1,-33,618),(26,-30,621),(42,-23,611),(35,-25,600),(-12,-27,600),(-29,-21,611)])]:
    curved_plate(name,poly,armor)
    stroke(name+' lower seam',[poly[-2],poly[-1],poly[0]],.65,hairdark)
# Back armor follows actual silhouette instead of a flat back plate.
loft('back upper shell',[(-9,18,690,48,23),(-12,22,706,59,23),(-13,24,727,59,20),(-18,23,743,42,14)],black,48,1)
for z,w in [(687,40),(670,36),(652,34),(634,33)]:
    conform('back articulated rib '+str(z),core_surface,[(-w+5,27,z),(4,40,z-5),(w+5,27,z)],2.5,armor)
# Belt and pleated armored miniskirt.
loft('waist belt',[(15,9,599,51,34),(15,9,602,53,36),(14,8,620,49,34),(14,8,624,48,33)],black,64,0)
panel('belt clasp',[(-8,-30,620),(17,-32,620),(17,-33,600),(-8,-31,600)],armor,5,1)
for x in [-29,37]:panel('belt loop '+str(x),[(x,-28,624),(x+7,-29,624),(x+7,-31,596),(x,-30,596)],black,6,1)
N=128;vs=[];fs=[]
for k,(z,rx,ry) in enumerate([(602,49,33),(598,51,35),(580,59,40),(557,73,48),(550,74,48)]):
    for j in range(N):
        a=2*pi*j/N;fold=(.5+.5*cos(a*16))
        d=(2 if k<2 else 6)*fold
        hem=(sin(3*a+.3)*4+sin(a)*3+cos(a)*7)*(k/4)
        vs.append((17+(rx+d)*cos(a),12+(ry+d*.6)*sin(a),z+hem))
for k in range(4):
    for j in range(N):fs.append(((k+1)*N+j,(k+1)*N+(j+1)%N,k*N+(j+1)%N,k*N+j))
o=mesh('sixteen deep skirt pleats',vs,fs,black)
s=o.modifiers.new('hem thickness','SOLIDIFY');s.thickness=3
b= o.modifiers.new('rounded pleat creases','BEVEL');b.width=.8;b.segments=2
for j in range(16):
    a=j*2*pi/16
    stroke('pleat edge %02d'%j,[(17+53*cos(a),12+37*sin(a),595),(17+63*cos(a+.025),12+43*sin(a+.025),575+cos(a)*3),(17+80*cos(a+.04),12+52*sin(a+.04),552+sin(3*a+.3)*4+cos(a)*7)],.6,armor)
# Long pointed hip plates, including strong red front left blade.
panel('left hip blade',[(-58,-27,596),(-12,-36,592),(-31,-44,467)],black,4,1)
panel('left hip red inlay',[(-48,-31,581),(-21,-38,580),(-31,-46,495)],redhi,1,.6)
panel('right hip blade',[(48,-17,597),(80,-8,583),(109,-5,534),(63,-29,554)],black,4,1)
panel('right hip red inlay',[(58,-22,584),(77,-13,578),(96,-10,548),(65,-29,562)],red,1,.6)

# Legs: supporting leg is straight with a subtle knee, opposite leg folds backward.
tube('left bare upper thigh',[(-21,12,563),(-24,8,542),(-22,7,518),(-21,9,490)],[(29,28),(30,28),(27,25),(25,23)],skin,32,7)
tube('right bare upper thigh',[(49,8,561),(50,-1,544),(51,-14,528),(51,-24,510)],[(31,29),(32,30),(31,28),(29,27)],skin,40,8)
tube('left thigh high stocking',[(-21,9,494),(-20,9,470),(-17,8,412),(-15,8,357),(-15,10,328)],[(25,24),(26,25),(24,23),(20,20),(20,20)],black,40,7)
tube('left stocking rolled rim',[(-21,9,493),(-21,9,489)],[ (26,25),(26,25)],black,40,2)
raised_path=[(51,-19,519),(50,-46,495),(46,-94,461),(42,-135,438),(40,-157,424),(40,-161,417),(44,-151,406),(55,-112,385),(71,-57,355),(89,18,313),(98,72,282),(98,91,270)]
raised_radius=[(30,28),(31,29),(30,28),(28,26),(25,24),(24,23),(24,23),(25,24),(27,25),(24,23),(19,20),(17,18)]
raised_leg=tube('right curved stocking',raised_path,raised_radius,black,48,9)
tube('right thigh stocking rim',[(51,-19,520),(51,-24,515)],[(31,29),(31,29)],black,48,3)

def front_project(objects,queries,offset=.7):
    """Attach trim to the actual curved front surface; no hand-guessed depth."""
    bvh=[]
    for ob in objects:
        bvh.append(BVHTree.FromPolygons([v.co[:] for v in ob.data.vertices],[tuple(p.vertices) for p in ob.data.polygons]))
    pts=[]
    for x,_,z in queries:
        hits=[]
        for tree in bvh:
            loc,normal,index,distance=tree.ray_cast(Vector((x,-1000,z)),Vector((0,1,0)))
            if loc is not None:hits.append(loc)
        if hits:
            hit=min(hits,key=lambda p:p.y);pts.append((hit.x,hit.y-offset,hit.z))
    if len(pts)<2:raise RuntimeError('Surface trim failed to find its supporting leg')
    return pts

garter_query=catmull([(23,0,500),(34,0,500),(47,0,497),(60,0,489),(72,0,477),(75,0,470)],6)
garter_pts=front_project([raised_leg],garter_query,.8)
tube('right thigh garnet garter',garter_pts,[2.4]*len(garter_pts),redhi,12,1)
sus_query=catmull([(49,0,551),(47,0,534),(44,0,514),(41,0,499)],6)
sus_pts=front_project([bpy.data.objects['HERO right bare upper thigh'],raised_leg],sus_query,.9)
tube('right thigh vertical suspender',sus_pts,[2.8]*len(sus_pts),red,12,1)
uv('garter clasp',sus_pts[-1],(3.8,1.8,5),armor)
# Main boot shafts shaped with high calf and tapered ankle.
tube('supporting long boot',[(-15,10,344),(-15,12,324),(-13,14,293),(-9,17,245),(-5,18,187),(-5,18,116),(-5,18,63)],[(21,21),(24,25),(27,27),(28,28),(23,24),(17,19),(18,20)],black,40,8)
raised_calf=tube('raised boot calf',raised_path[6:],[(24.5,23.5),(25.5,24.5),(27.5,25.5),(24.5,23.5),(19.5,20.5),(17.5,18.5)],black,48,9)
uv('left soft kneecap',(-15,-9,331),(21,8,26),cloth)
for x,y,z in [(-15,10,334)]:
    stroke('boot knee V seam',[(x-22,y-15,z+12),(x-10,y-24,z-8),(x,y-26,z-13),(x+18,y-18,z+2)],1.7,edge)
panel('supporting upper boot blade',[(-42,-5,355),(-27,-18,321),(-1,-17,299),(16,-1,340),(4,1,282),(-19,-10,271)],black,5,1)
panel('supporting outer calf wing',[(-55,11,260),(-39,-1,237),(3,-10,211),(11,4,242),(9,8,176),(-18,-3,168)],black,5,1)
panel('supporting lower wing',[(-36,11,153),(-20,1,138),(6,-2,121),(12,11,151),(13,11,88),(-15,0,86)],black,4,1)
# Use the finished, evaluated boot and its rigid guards together.
def boot_trim(name,targets,control,r,material):
    surfaces=[evaluated_surface(n) for n in targets]
    pts=[]
    for x,_,z in catmull(control,13):
        hits=[b.ray_cast(Vector((x,-200,z)),Vector((0,1,0)))[0] for b in surfaces]
        hits=[p for p in hits if p is not None]
        if not hits:continue
        p=min(hits,key=lambda q:q.y)
        pts.append(tuple(p-Vector((0,r*.27,0))))
    if len(pts)<28:raise RuntimeError('Insufficient support for '+name)
    rr=[r*min(1,.28+.24*min(i,len(pts)-1-i)) for i in range(len(pts))]
    tube(name,pts,rr,material,12,1)
boot_trim('calf red diagonal',['supporting long boot','supporting outer calf wing'],[(-46,0,249),(-31,0,229),(-10,0,216),(8,0,218)],1.75,redhi)
boot_trim('left stocking red trace',['left thigh high stocking','left soft kneecap','supporting long boot','supporting upper boot blade'],[(-38,0,352),(-25,0,340),(-8,0,353),(4,0,378)],1.48,red)
panel('raised boot ankle blade',[(75,58,309),(82,61,282),(106,72,267),(119,85,306),(112,97,257),(93,89,252)],black,4,1)
scarlet_query=catmull([(70,0,384),(84,0,363),(99,0,338),(108,0,313),(109,0,292)],8)
scarlet_pts=front_project([raised_calf],scarlet_query,1.0)
tube('raised boot shin scarlet',scarlet_pts,[1.9]*len(scarlet_pts),redhi,12,1)
# Two thin textile compression folds replace the former detached spherical knee.
for zi in [407,400]:
    pp=front_project([raised_leg],catmull([(24,0,zi),(35,0,zi-2),(48,0,zi-3),(60,0,zi-1)],5),.35)
    tube('raised knee fabric crease '+str(zi),pp,[.6]*len(pp),cloth,8,1)

# Shoe lasts use explicit cross sections. The thin red bottom is a single
# continuous arched shell with a flat forefoot, not a chain of curved tubes.
def shoe_last(name,sections):
    # cx, y, width, outsole bottom, upper silhouette
    rows=catmull(sections,5);vs=[];fs=[];N=40
    for cx,y,w,bot,top in rows:
        w=max(.6,w)
        for j in range(N):
            a=2*pi*j/N
            vs.append((cx+w*cos(a),y,bot+4+(top-bot-4)*(sin(a)+1)/2))
    for k in range(len(rows)-1):
        for j in range(N):fs.append((k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j))
    fs.extend([tuple(reversed(range(N))),tuple((len(rows)-1)*N+j for j in range(N))])
    return mesh(name,vs,fs,black)
def sole_shell(name,sections):
    rows=catmull(sections,5);vs=[];fs=[]
    for cx,y,w,bot,top in rows:
        w=max(.6,w);bot=max(0,bot) if 'supporting' in name else bot
        vs.extend([(cx-w,y,bot+4),(cx+w,y,bot+4),(cx+w,y,bot),(cx-w,y,bot)])
    for k in range(len(rows)-1):
        for j in range(4):fs.append((k*4+j,k*4+(j+1)%4,(k+1)*4+(j+1)%4,(k+1)*4+j))
    fs.extend([(3,2,1,0),tuple((len(rows)-1)*4+j for j in range(4))])
    return bevel(mesh(name,vs,[tuple(reversed(f)) for f in fs],red,False),.7,3)
support_last=[(-7,39,12,27,55),(-5,27,19,24,72),(-3,9,20,17,60),(2,-20,24,2,39),(9,-45,24,0,27),(14,-65,18,0,20),(17,-74,1,0,8)]
shoe_last('supporting shoe vamp',support_last)
sole_shell('supporting red outsole',support_last)
tube('supporting stiletto heel',[(-7,33,39),(-7,36,26),(-6,38,5),(-6,38,0)],[(13,11),(9,8),(5.5,5),(5.5,5)],redhi,24,5)
stroke('supporting ankle steel ring',[(-23,8,78),(-16,-1,75),(-3,-4,73),(12,1,76)],2.2,edge)
raised_last=[(99,113,11,262,287),(99,99,18,250,288),(97,79,20,235,274),(93,57,21,214,252),(90,43,18,203,231),(88,34,11,197,215),(87,30,1,195,202)]
shoe_last('raised shoe vamp',raised_last)
sole_shell('raised red outsole',raised_last)
tube('raised stiletto heel',[(99,113,270),(100,121,253),(101,133,234),(101,135,229)],[(12,10),(8,7),(4,4),(4.5,4)],red,24,5)

# Upper arms and elbow gauntlets; hanging fabric belongs to the assembly script.
tube('left shoulder sleeve',[(-65,5,735),(-83,3,725),(-99,1,711)],[(21,20),(22,21),(21,20)],black,32,6)
tube('left upper arm black',[(-94,1,714),(-121,-2,688),(-153,-7,660),(-181,-10,640)],[(22,21),(22,21),(19,18),(17,17)],black,32,7)
uv('left elbow articulation',(-180,-10,641),(20,19,20),armor)
tube('left forearm gauntlet',[(-181,-10,640),(-165,-22,624),(-139,-39,603),(-111,-57,587),(-95,-65,580)],[(18,17),(21,20),(19,18),(14,13),(12,11)],black,32,6)
tube('left crimson cuff',[(-104,-59,586),(-95,-65,579),(-88,-69,574)],[(15,14),(16,15),(14,13)],red,32,4)
tube('right shoulder sleeve',[(45,3,741),(62,1,728),(78,-3,714)],[(21,19),(22,21),(20,19)],black,32,6)
tube('right upper arm black',[(76,-3,716),(95,-7,701),(115,-12,687),(126,-15,680)],[(21,20),(21,20),(18,17),(17,17)],black,32,7)
uv('right elbow articulation',(126,-15,680),(19,18,19),armor)
tube('right extended gauntlet',[(126,-15,680),(143,-19,694),(163,-25,715),(184,-31,737),(202,-35,748)],[(19,18),(21,19),(18,17),(14,13),(12,11)],black,32,7)
stroke('raised gauntlet seam',[(145,-37,696),(165,-42,716),(191,-45,740)],1,edge)
tube('right glove flared cuff',[(194,-33,743),(202,-35,749),(211,-36,755)],[(14,13),(17,15),(15,13)],red,32,4)
# Gesturing open right hand: broad palm plus five separated anatomical fingers.
tube('right glove palm',[(207,-36,752),(220,-38,761),(234,-39,765),(243,-39,766)],[(12,10),(14,10),(14,9),(10,7)],red,28,6)
fingers=[
 ('index',[(239,-44,773),(255,-46,777),(270,-46,782),(282,-46,789)],[5.4,4.6,3.6,1.5]),
 ('middle',[(242,-37,768),(256,-38,771),(269,-39,777),(276,-40,780)],[5.3,4.5,3.5,1.6]),
 ('ring',[(239,-30,765),(250,-29,766),(260,-30,769),(267,-32,773)],[4.9,4.2,3.3,1.5]),
 ('little',[(235,-24,761),(243,-22,760),(251,-23,763),(256,-25,767)],[4.2,3.8,2.8,1.2]),
 ('thumb',[(221,-45,757),(231,-50,754),(241,-51,756),(247,-49,761)],[6,5,3.8,1.6])]
for name,pts,rr in fingers:
    rr=[r*f for r,f in zip(rr,[1,.93,.84,.65])]
    tube('right separated '+name,pts,rr,red,20,7)
    stroke('right '+name+' knuckle seam',[pts[1],tuple((Vector(pts[1])+Vector(pts[2]))/2)],.45,redhi)
# Left hand rests down the hip, palm gently cupped and fingers relaxed.
tube('left glove palm',[(-91,-68,577),(-87,-73,564),(-88,-76,550),(-89,-77,544)],[(12,10),(15,10),(14,9),(10,7)],red,28,6)
leftf=[('index',[(-78,-79,549),(-77,-82,534),(-76,-79,521),(-70,-75,517)],[4.7,4.2,3.4,1.5]),('middle',[(-87,-83,545),(-89,-86,527),(-87,-83,512),(-82,-78,508)],[5,4.5,3.5,1.5]),('ring',[(-96,-80,546),(-99,-82,530),(-97,-79,516),(-93,-75,512)],[4.8,4.2,3.4,1.4]),('little',[(-102,-73,550),(-108,-75,536),(-107,-73,526),(-102,-69,523)],[4,3.7,3,1.3]),('thumb',[(-77,-70,563),(-68,-73,553),(-63,-73,544),(-59,-70,542)],[6,5,3.7,1.4])]
for name,pts,rr in leftf:tube('left separated '+name,pts,[r*f for r,f in zip(rr,[1,.94,.86,.7])],red,20,7)

# Head: all features use the same turned head frame; no untransformed facial decals.
HC=Vector((-46,0,824))
HM=Matrix.Rotation(math.radians(72),4,'Z') @ Matrix.Rotation(math.radians(-7),4,'X') @ Matrix.Rotation(math.radians(-7),4,'Y')
def H(p):return tuple(HC+HM.to_3x3()@Vector(p))
def headmesh(name,vs,fs,m,smooth=True,sub=0):return mesh(name,[H(p) for p in vs],fs,m,smooth,sub)
def htube(name,pts,rr,m,sides=20,steps=6):return tube(name,[H(p) for p in pts],rr,m,sides,steps)
def hstroke(name,pts,r,m):return stroke(name,[H(p) for p in pts],r,m)
def huv(name,p,scale,m):
    o=uv(name,H(p),scale,m);o.rotation_euler=HM.to_euler();return o
# Purpose-shaped anime head: widest cheeks below eyes, tapered jaw and small chin.
rings=[(-55,-14,3,6),(-52,-11,12,14),(-45,-6,23,21),(-34,-2,34,30),(-17,0,44,35),(4,0,46,38),(24,2,45,39),(43,4,39,35),(56,6,27,25),(62,6,8,9)]
vs=[];fs=[];n=64
for z,cy,rx,ry in rings:
    for j in range(n):
        a=2*pi*j/n;x=rx*cos(a);y=cy+ry*sin(a)
        # A gentler face plane, protruding cheeks and tiny facial relief.
        if sin(a)<0:
            y=cy-ry*((-sin(a))**.65)
        vs.append((x,y,z))
for k in range(len(rings)-1):
    for j in range(n):fs.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
fs.extend([tuple(reversed(range(n))),tuple((len(rings)-1)*n+j for j in range(n))])
face_obj=headmesh('sculpted face and jaw',vs,fs,skin,True,2)
# Small ears partly concealed by bob.
for s in [-1,1]:
    huv('human ear '+str(s),(s*43,0,-14),(8,7,14),skin)
    huv('ear concha '+str(s),(s*47,-4,-13),(3,3,7),blush)
# Tiny sculpted nose wedge, with a rounded skin tip.
headmesh('subtle nose bridge',[(-3,-36,12),(3,-36,12),(-3,-40,-8),(3,-40,-8),(0,-46,-13),(-4,-39,-16),(4,-39,-16)],[(0,1,3,2),(2,3,4),(2,4,5),(3,6,4),(5,4,6),(0,2,5),(1,6,3)],skinlight,True,2)
hstroke('left nostril',[(-4,-40,-16),(-2,-42,-17)],.5,mouthmat)
# The tiny mouth is projected onto the evaluated sculpt, so it cannot float
# away from the cheek in the right-side view.
bpy.context.view_layer.update()
ev=face_obj.evaluated_get(bpy.context.evaluated_depsgraph_get());fm=ev.to_mesh()
face_bvh=BVHTree.FromPolygons([v.co[:] for v in fm.vertices],[tuple(p.vertices) for p in fm.polygons]);ev.to_mesh_clear()
face_dir=HM.to_3x3()@Vector((0,1,0))
def face_ink(name,local_pts,r,material):
    pts=[]
    for x,y,z in catmull(local_pts,5):
        hit,n,_,_=face_bvh.ray_cast(Vector(H((x,-150,z))),face_dir)
        if hit is not None:pts.append(tuple(hit-face_dir*.10))
    return tube(name,pts,[r]*len(pts),material,10,1)
face_ink('delicate closed mouth',[(-7,0,-29),(-2,0,-29.4),(3,0,-29.25),(7,0,-28.8)],.50,mouthmat)
face_ink('lower lip light',[(-3,0,-31),(1,0,-31.4),(4,0,-31)],.32,skinlight)

# Conformal eye decoration. All layers use a single projected porcelain surface.
# Iris, glints and pupil are clipped within the eyelids before they are projected.
def painted(x,z,d):
    p=face_bvh.ray_cast(Vector(H((x,-145,z))),face_dir)[0]
    if p is None:raise ValueError(('face mask missed surface',x,z))
    return tuple(p-face_dir*d)
def eyelid(s,x):
    u=(x-s*20.5)/15.2
    z=2.8+s*2.4*u
    h=max(0,1-u*u)**.74
    return z-5.45*h,z+6.18*h
def lens(s,x,z,d):
    l,u=eyelid(s,x)
    a=max(0,(u-z)*(z-l)/33.85)
    return painted(x,z,.22+.68*a+d)
def patch(s,key,material,cx,rx,d,cz=0,rz=None):
    vs=[];faces=[];M=10;N=36
    for j in range(N+1):
        t=-.99998*cos(pi*j/N)
        x=cx+rx*t
        a,b=eyelid(s,x)
        if rz is not None:
            v=rz*math.sqrt(max(0,1-t*t))
            a=max(a,cz-v);b=min(b,cz+v)
        if b<=a:raise RuntimeError((key,t,a,b))
        for k in range(M+1):
            z=a+(b-a)*k/M
            i=len(vs);vs.append(lens(s,x,z,d))
            if j and k:faces.append((i-M-2,i-1,i,i-M-1))
    return mesh(key+' '+str(s),vs,faces,material)
for s in (-1,1):
    c=20.5*s
    irisX=c+1.15
    patch(s,'eye white',ivory,c,15.2,0)
    patch(s,'garnet iris',iris,irisX,6.8,.23,3.55,7.25)
    patch(s,'iris ember',irislight,irisX,4.65,.42,1.05,3.04)
    patch(s,'eye pupil',ink,irisX,3.62,.60,4.2,5.5)
    patch(s,'eye catchlight',white,irisX-2.32,1.22,.78,5.8,1.14)
    patch(s,'eye glimmer',white,irisX+2.05,.56,.85,.64,.57)
    pts=[];r=[]
    for i in range(31):
        t=-.997+1.994*i/30
        x=c+s*15.2*t
        l,u=eyelid(s,x)
        pts.append(painted(x,u+.16,.96))
        r.append(.24+.98*(1-t*t)**.5+.33*(t+1))
    pts.extend([painted(c+s*16.9,6.9,.84),painted(c+s*18.2,9.1,.55)])
    r.extend([.88,.09])
    tube('upper eyelid '+str(s),pts,r,ink,10,2)
    pts=[];r=[]
    for i in range(19):
        t=-.84+1.83*i/18
        x=c+s*15.2*t
        l,u=eyelid(s,x);pts.append(painted(x,l,.65));r.append(.085+.45*(i/18))
    tube('lower fine eyelid '+str(s),pts,r,mouthmat,8,2)
    face_ink('eyebrow '+str(s),[(s*8,0,16),(s*17,0,20),(s*25,0,21.4),(s*32,0,19.5)],.92,hairdark)
    face_ink('upper lid fold '+str(s),[(s*13,0,10.5),(s*22,0,13),(s*30,0,12.6)],.34,mouthmat)

# Hair cap is open at the face; layered sculpted locks create the bob silhouette.
vs=[];fs=[];N=64;K=18
for k in range(K):
    t=k/(K-1);phi=.035+t*2.05
    for j in range(N):
        a=2*pi*j/N
        front=max(0,-sin(a))
        # Front cap stops above eyes, side/back wraps to the nape.
        ph=phi-(t**4)*front*.85
        vs.append((52*sin(ph)*cos(a),8+45*sin(ph)*sin(a),10+64*cos(ph)))
for k in range(K-1):
    for j in range(N):fs.append(((k+1)*N+j,(k+1)*N+(j+1)%N,k*N+(j+1)%N,k*N+j))
headmesh('hair crown understructure',vs,fs,hair,True,1)

def lock(name,pts,widths,depths,accent=True):
    # A flattened, radial ribbon cross section yields broad sculpted strands
    # rather than the previous repeated round ropes.
    rows=catmull([tuple(p)+(w,d*.57) for p,w,d in zip(pts,widths,depths)],8)
    verts=[];faces=[];ridge=[];N=16
    for i,row in enumerate(rows):
        p=Vector(row[:3]);t=Vector(rows[min(i+1,len(rows)-1)][:3])-Vector(rows[max(i-1,0)][:3]);t.normalize()
        outward=Vector((p.x*.8,p.y-8,p.z*.15))
        outward=(outward-t*outward.dot(t)).normalized()
        side=t.cross(outward).normalized()
        for j in range(N):
            a=2*pi*j/N
            verts.append(tuple(p+side*(max(.1,row[3])*cos(a))+outward*(max(.1,row[4])*sin(a))))
        ridge.append(tuple(p+outward*(max(.1,row[4])+.18)))
    for i in range(len(rows)-1):
        for j in range(N):faces.append((i*N+j,(i+1)*N+j,(i+1)*N+(j+1)%N,i*N+(j+1)%N))
    faces.extend([tuple(range(N)),tuple(reversed([(len(rows)-1)*N+j for j in range(N)]))])
    o=headmesh(name,verts,faces,hair)
    if accent:
        htube(name+' satin ridge',ridge,[.32]*len(ridge),hairhi,8,1)
    return o

# Back curtain consists of overlapping gently twisting locks, each with a pointed end.
for j in range(15):
    a=(-.05+j/(14)*(pi+0.10)) # right side round back to left side
    x=cos(a);y=sin(a)
    sweep=sin(j*1.7)*3
    pts=[(x*10,8+y*10,70),(x*32+sweep,10+y*31,58),(x*47+sweep,9+y*42,27),(x*49+sweep,8+y*44,-7),(x*43,9+y*41,-33+sin(j)*3),(x*35+sin(j)*5,9+y*30,-46+sin(j*1.8)*7)]
    w=1+.14*sin(j*2.1)
    lock('back bob lock %02d'%j,pts,[2,8*w,10*w,10*w,7*w,.5],[2,4,4.7,4.4,3.4,.4],j%3==0)
# Side locks curve toward the cheeks and turn inward near the chin.
for s in [-1,1]:
    lock('outer side sweep '+str(s),[(s*21,-4,68),(s*43,-12,48),(s*52,-15,15),(s*51,-16,-17),(s*44,-18,-44),(s*33,-14,-49)],[3,10,12,11,7,.6],[2,5,6,6,4,.5])
    if s<0:
        lock('cheek framing curl '+str(s),[(-27,-18,62),(-44,-24,43),(-49,-22,16),(-45,-27,-8),(-34,-33,-25),(-26,-27,-30)],[3,8,7,7,4,.3],[2,4,4,4,3,.3])
    else:
        lock('cheek framing curl '+str(s),[(s*21,-21,62),(s*39,-31,41),(s*43,-37,14),(s*39,-37,-10),(s*30,-33,-24),(s*26,-29,-29)],[3,10,10,8,6,.5],[2,5,6,5,4,.4])
    lock('temple layered tip '+str(s),[(s*37,-8,48),(s*49,-22,22),(s*48,-27,-5),(s*45,-27,-27),(s*40,-21,-39)],[4,10,9,6,.5],[2,4,5,4,.5])
# Swept bangs create asymmetric pointed negative spaces above the eyes.
bangs=[
 ([(-10,-15,72),(-27,-32,57),(-34,-38,37),(-35,-38,22),(-29,-36,12)],[3,10,9,6,.5],[2,5,5,3,.5]),
 ([(4,-18,73),(-7,-36,58),(-15,-45,38),(-13,-46,21),(-6,-44,9)],[3,11,12,7,.5],[2,5,6,4,.4]),
 ([(19,-12,67),(14,-33,53),(4,-45,36),(0,-46,23),(5,-44,15)],[3,10,10,6,.5],[2,5,6,4,.4]),
 ([(28,-7,62),(32,-28,43),(25,-40,29),(16,-44,20),(10,-43,13)],[3,9,10,5,.5],[2,5,5,3,.4]),
 ([(-32,-6,59),(-44,-21,39),(-47,-26,20),(-46,-25,3),(-42,-22,-9)],[2,8,7,5,.4],[2,4,4,3,.4])]
for j,(p,w,d) in enumerate(bangs):lock('sculpted fringe %02d'%j,p,w,d)
# Fine lifted wisps break the overly regular bob edge and give the fringe motion.
lock('flying fringe outer left',[(-25,-19,62),(-40,-29,39),(-47,-30,18),(-48,-25,-9),(-41,-19,-22)],[2,6,6,3,.25],[1,3,3,2,.25])
lock('flying fringe outer right',[(26,-13,61),(40,-32,36),(44,-37,10),(40,-33,-13),(48,-22,-21)],[2,7,7,4,.25],[1,3,3,2,.25])
lock('nape swept wisp left',[(-37,20,16),(-54,19,-12),(-50,16,-40),(-37,10,-53),(-25,2,-52)],[2,8,7,4,.3],[1,3,3,2,.3])

# Two actual triangular cat ears with inset red/grey inner ear and crisp metallic rims.
for s in [-1,1]:
    # A genuine common apex prevents the old thick extruded tip reading as a
    # square rod from the side. Slightly splayed ear faces remain triangular.
    ec=Vector((s*37,6 if s<0 else 27,65));er=Matrix.Rotation(math.radians(-26),3,'Z')
    def E(p):return tuple(ec+er@Vector(p))
    tip=45 if s<0 else 47
    vs=[E((-16,-7,-3)),E((16,-7,-3)),E((16,7,-4)),E((-16,7,-4)),E((s*6,0,tip))]
    headmesh('cat ear outer '+str(s),vs,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],black,False,0)
    ins=[E((-10,-7.3,2)),E((10,-7.3,2)),E((s*5,-1.5,tip-10))]
    headmesh('cat ear inset '+str(s),ins,[(0,1,2)],red,False)
    hstroke('cat ear pale inner rim '+str(s),[ins[0],ins[2],ins[1]],.8,armor)

# Discreet seams and fasteners complete the manufactured figurine finish.
for part,p in [('upper left rib',(-46,-34,683)),('upper right rib',(44,-36,683)),('waist shield',(-19,-30,613)),('waist shield',(33,-26,613))]:
    xyz=evaluated_surface(part).find_nearest(Vector(p))[0]
    uv('armor micro rivet',tuple(xyz),(1.7,1.15,1.7),edge)
for s in [-1,1]:
    x=-78 if s<0 else 55
    uv('shoulder black socket '+str(s),(x,5,731),(23,22,23),black)

# A modest counter-turn through the waist gives the torso a continuous spiral.
# Its influence reaches zero below the shoulder sockets, preserving sleeve joints.
torso_prefixes=('corset continuous','left sculpted cuirass','right sculpted cuirass','cuirass layered','left breast','right breast','sternum inset','navel inset','upper left rib','upper right rib','middle left rib','middle right rib','lower abdomen','waist','back upper shell','back articulated','belt','sixteen deep skirt','pleat edge','left hip','right hip','armor micro rivet')
for ob in list(COL.objects):
    short=ob.name.removeprefix('HERO ')
    if ob.type!='MESH' or not short.startswith(torso_prefixes):continue
    inv=ob.matrix_world.inverted()
    for v in ob.data.vertices:
        p=ob.matrix_world@v.co
        t=max(0,min(1,(730-p.z)/170))
        a=math.radians(-9*t);x=p.x-8;y=p.y-5
        p.x=8+x*cos(a)-y*sin(a)+3*t
        p.y=5+x*sin(a)+y*cos(a)
        v.co=inv@p

# Enlarge the shoe lasts without changing leg attachments.
support_names=['supporting shoe vamp','supporting red outsole','supporting stiletto heel']
raised_names=['raised shoe vamp','raised red outsole','raised stiletto heel']
for names,pivot,sx,sy in [(support_names,Vector((-5,18,63)),1.20,1.32),(raised_names,Vector((98,84,269)),1.045,1.08)]:
    for name in names:
        ob=bpy.data.objects.get('HERO '+name)
        for v in ob.data.vertices:
            v.co.x=pivot.x+(v.co.x-pivot.x)*sx
            v.co.y=pivot.y+(v.co.y-pivot.y)*sy
# Rear counter wraps around the heel cup, narrowing to a raised central point.
rv=[];rf=[];steps=24
counter=[(251,7,114,6),(258,12,112,8),(267,15,109,10),(281,14,107,10),(289,9,103,9),(299,4,98,6),(307,.6,96,1)]
for k,(z,w,cy,d) in enumerate(counter):
    for j in range(steps+1):
        a=pi*(j/steps-.5)*.94
        rv.append((99+w*sin(a),cy+d*cos(a),z-abs(sin(a))**2*min(9,k*2)))
        t=len(rv)-1
        if k and j:rf.append((t-steps-2,t-1,t,t-steps-1))
counter_ob=mesh('raised scarlet heel counter',rv,[tuple(reversed(f)) for f in rf],red,True,1)
solid=counter_ob.modifiers.new('Moulded counter lip','SOLIDIFY');solid.thickness=2.75;solid.offset=-1
bevel(counter_ob,.58,2)
# Ground the evaluated forefoot and heel independently. A slanted heel terminal
# ring can otherwise lift the forefoot when an entire shoe is translated at once.
def evaluated_min_z(ob):
    bpy.context.view_layer.update()
    eo=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    z=min((eo.matrix_world@v.co).z for v in me.vertices)
    eo.to_mesh_clear();return z
sole_ob=bpy.data.objects['HERO supporting red outsole']
heel_ob=bpy.data.objects['HERO supporting stiletto heel']
sole_shift=evaluated_min_z(sole_ob)
for name in ['supporting red outsole','supporting shoe vamp']:
    for v in bpy.data.objects['HERO '+name].data.vertices:v.co.z-=sole_shift
heel_shift=evaluated_min_z(heel_ob)
for v in heel_ob.data.vertices:v.co.z-=heel_shift
bpy.context.view_layer.update()
COL['support_forefoot_evaluated_min_z']=evaluated_min_z(sole_ob)
COL['support_heel_evaluated_min_z']=evaluated_min_z(heel_ob)
COL['raised_knee_center']=[40,-161,417]
COL['raised_trim_surface_projected']=True

# The scene remains composable; metadata helps assembly and inspection.
COL['reference']='7.jpg front; 6.jpg low side; 5.jpg and 4.jpg rear'
COL['coordinate_system']='pixel scale, front -Y, image right +X, up +Z'
COL['artist_notes']='Turned anime face, layered bob, individual fingers, arched stilettos, asymmetrical articulated pose.'
