"""Reference 07: little glass mushroom gardener. Blender 4.5, standalone geometry.
Front is -Y. Units follow reference pixels. Base contact is Z=0.
Glass materials: DOME07_ClearGlass (alpha .105, transmission .20),
DOME07_GlassRolledEdge (alpha .44, transmission .24).
No scene setup, camera, save, export, or parent control is created.
"""
import bpy
import math
from mathutils import Vector
from math import sin, cos, pi, sqrt

P = 'DOME07_'
def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
def mat(name, color, rough=.3, metal=0, alpha=1, trans=0, coat=.3):
    m=bpy.data.materials.new(P+name); m.use_nodes=True
    c=tuple(linear(x) for x in color)
    m.diffuse_color=(*c,alpha)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Alpha'].default_value=alpha
    p.inputs['Transmission Weight'].default_value=trans
    p.inputs['IOR'].default_value=1.45
    p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.13
    if alpha < 1:
        m.surface_render_method='DITHERED'
        m.use_transparent_shadow=True
    return m
cream=mat('WarmPorcelain',(0.92,.84,.62),.32)
skin=mat('FaceIvory',(0.95,.87,.69),.34)
earin=mat('EarInset',(0.84,.70,.49),.4)
blush=mat('RoseCheeks',(.79,.46,.44),.48)
eye=mat('ForestEyes',(.15,.37,.26),.25)
dark=mat('FreckleBrown',(.25,.16,.11),.45)
ivory=mat('MouthCream',(1,.93,.75),.4)
maroon=mat('BurgundyCoat',(.35,.16,.20),.23,coat=.5)
seam=mat('CoatSeams',(.49,.27,.28),.32)
mint=mat('MintSleeve',(.60,.72,.62),.25)
blue=mat('BlueLavenderMittens',(.61,.71,.77),.23,coat=.5)
purple=mat('MittenLowerTint',(.60,.49,.57),.34)
mittenmat=blue.copy();mittenmat.name=P+'MittenSoftColorGradient'
vc=mittenmat.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='MittenGradient'
mittenmat.node_tree.links.new(vc.outputs['Color'],mittenmat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
leafgreen=mat('LeafGreen',(.40,.65,.42),.27)
leaflight=mat('LeafVeins',(.69,.82,.54),.35)
leafdark=mat('LeafGrooves',(.27,.49,.30),.35)
yellow=mat('ButterYellowSoles',(.94,.78,.32),.3)
gold=mat('BasketGoldenStraw',(.84,.65,.22),.36)
goldlight=mat('BasketLightWeave',(.98,.82,.38),.33)
groove=mat('SoleRecess',(.62,.43,.14),.4)
mush=mat('MushroomDustyRose',(.64,.33,.35),.24)
under=mat('MushroomUnderside',(.79,.63,.53),.4)
aqua=mat('PaleTurquoise',(.48,.75,.77),.22)
glass=mat('ClearGlass',(.63,.77,.69),.045,alpha=.105,trans=.20,coat=.9)
rim=mat('GlassRolledEdge',(.53,.68,.52),.055,alpha=.44,trans=.24,coat=.8)
gleam=mat('GlassSoftReflection',(.92,.98,.94),.055,alpha=.20,coat=.7)
reflection=mat('GlassDefinedReflections',(.98,1,.99),.055,alpha=.64,coat=.75)
for m in [glass,rim,gleam]:
    m.node_tree.nodes.get('Principled BSDF').inputs['Coat Roughness'].default_value=.055

def mesh(name, verts, faces, material, sub=0):
    me=bpy.data.meshes.new(P+name+'Mesh'); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(P+name,me); bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material)
    for f in me.polygons: f.use_smooth=True
    if sub:
        mod=ob.modifiers.new('Sculpted smoothing','SUBSURF'); mod.levels=sub; mod.render_levels=sub
    return ob
def uv(name, loc, scale, material, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc)
    o=bpy.context.object; o.name=P+name; o.scale=scale
    o.data.materials.append(material)
    for f in o.data.polygons:f.use_smooth=True
    return o
def tube(name, points, radius, material, cyclic=False, resolution=2):
    c=bpy.data.curves.new(P+name+'Curve','CURVE'); c.dimensions='3D'; c.resolution_u=5
    c.bevel_depth=radius;c.bevel_resolution=resolution
    s=c.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for b,p in zip(s.bezier_points,points):
        b.co=p;b.handle_left_type='AUTO';b.handle_right_type='AUTO'
    s.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(P+name,c);bpy.context.collection.objects.link(ob);ob.data.materials.append(material)
    return ob
def rings(name, profile, material, n=48, exponent=2, sub=1):
    # ring tuple: center_x, center_y, z, radius_x, radius_y
    v=[];f=[]
    for cx,cy,z,rx,ry in profile:
        for j in range(n):
            a=2*pi*j/n; ca=cos(a);sa=sin(a)
            v.append((cx+rx*math.copysign(abs(ca)**(2/exponent),ca),cy+ry*math.copysign(abs(sa)**(2/exponent),sa),z))
    for i in range(len(profile)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;f.append((a,b,b+n,a+n))
    f.append(tuple(reversed(range(n))));f.append(tuple((len(profile)-1)*n+j for j in range(n)))
    return mesh(name,v,f,material,sub)
def leaf(name, root, tip, width, material, vein=True, bulge=3, normal=(0,-1,0)):
    a=Vector(root);b=Vector(tip);d=b-a; nn=Vector(normal).normalized();side=d.cross(nn).normalized()
    v=[];f=[];steps=14;across=8
    for i in range(steps+1):
        t=i/steps;w=width*sin(pi*t)**.8
        for j in range(across+1):
            s=2*j/across-1
            p=a+d*t+side*(w*s)+nn*(bulge*sin(pi*t)*(1-s*s))
            v.append(tuple(p))
    for i in range(steps):
        for j in range(across):
            q=i*(across+1)+j; f.append((q,q+1,q+across+2,q+across+1))
    ob=mesh(name,v,f,material,1)
    sol=ob.modifiers.new('Soft leaf thickness','SOLIDIFY');sol.thickness=1.8
    if vein:
        pts=[tuple(a+d*t+nn*(bulge*sin(pi*t)+1)) for t in [0,.25,.5,.75,1]]
        tube(name+'Midrib',pts,.75,leaflight)
    return ob

# Broad sculpted green leaf saucer, with turned-up corners and curled back petiole.
v=[(0,0,8)]; f=[];N=80;NR=6
def leafedge(t):
    return (99*cos(t)*(1+.06*sin(3*t)),77*sin(t)*(1+.08*cos(2*t)),15+6*(.5+.5*sin(t)) + 6*abs(cos(t))**6+9*max(-sin(t),0)**42)
for k in range(1,NR+1):
    r=k/NR
    for j in range(N):
        t=2*pi*j/N;x,y,z=leafedge(t)
        v.append((x*r,y*r,8+(z-8)*r**3+2*sin(3*t)*r*r))
for j in range(N):f.append((0,1+j,1+(j+1)%N))
for k in range(NR-1):
    for j in range(N):
        a=1+k*N+j;b=1+k*N+(j+1)%N;f.append((a,b,b+N,a+N))
top_count=len(v)
top_faces=list(f)
v.append((0,0,0))
for k in range(1,NR+1):
    rr=k/NR
    for j in range(N):
        x,y,_=leafedge(2*pi*j/N)
        v.append((x*rr*.975,y*rr*.975,2.8*rr**4))
f.extend(tuple(top_count+i for i in reversed(face)) for face in top_faces)
for j in range(N):
    a=1+(NR-1)*N+j;b=1+(NR-1)*N+(j+1)%N
    f.append((a,a+top_count,b+top_count,b))
base=mesh('LeafSaucer',v,f,leafgreen,1)
tube('SaucerRoundLip',[leafedge(2*pi*j/36) for j in range(36)],6.25,leafgreen,True)
tube('LeafStem',[(0,58,15),(6,75,25),(12,75,42),(11,68,46)],9,leafgreen)
for s in [-1,1]:
    tube('SaucerVein'+str(s),[(0,-47,9),(s*32,-24,10),(s*72,12,15)],1,leafdark)

# Seated body and coat tails, visible from all sides.
rings('SeatedCreamBreeches',[(0,8,6,28,24),(0,8,9,44,32),(0,9,24,57,39),(0,11,49,62,41),(0,10,74,55,37),(0,6,92,39,28)],cream,exponent=2.7)
rings('BurgundyJacket',[(0,12,56,54,37),(0,10,65,66,43),(0,8,95,60,40),(0,5,133,51,35),(0,0,161,49,29),(0,0,170,36,25)],maroon,exponent=2.6)
for s in [-1,1]:
    verts=[(s*5,36,145),(s*52,24,142),(s*72,40,64),(s*5,52,76),(s*30,55,104)]
    ob=mesh('CoatTail'+str(s),verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],maroon,2)
    sol=ob.modifiers.new('Tail thickness','SOLIDIFY');sol.thickness=4
    tube('TailEdge'+str(s),[(s*7,50,73),(s*32,46,73),(s*56,39,76),(s*49,31,110)],1.3,seam)
    tube('CoatFrontSeam'+str(s),[(s*10,-31,162),(s*14,-36,124),(s*10,-34,86)],1.8,seam)
uv('Neck',(0,-1,173),(27,25,18),skin)
tube('GoldCollar',[(-40,-13,169),(-26,-27,175),(0,-29,178),(26,-26,175),(40,-11,169)],4,goldlight)
for z in [143,128,113]:uv('CoatButton'+str(z),(0,-36,z),(3.4,2.3,3.4),gold)

# Shoes project forward, exposing raised pale yellow soles with recessed treads.
for s in [-1,1]:
    x=s*42
    uv('Sock'+str(s),(x,1,49),(28,39,28),cream)
    uv('BurgundyShoe'+str(s),(x,-35,57),(34,48,39),maroon)
    # Sole is a rounded outline mesh, not a primitive slab.
    outline=[(-22,-36),(-30,-24),(-31,3),(-28,26),(-18,39),(0,43),(18,39),(28,27),(31,4),(29,-23),(21,-36),(0,-40)]
    vv=[]
    for yy,sc in [(-78,.91),(-82,1),(-86,.95)]:
        for xx,zz in outline:vv.append((x+xx*sc,yy,60+zz*sc))
    ff=[];n=len(outline)
    for k in range(2):
        for j in range(n):ff.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
    ff.append(tuple(reversed(range(n))));ff.append(tuple(2*n+j for j in range(n)))
    mesh('YellowSole'+str(s),vv,[tuple(reversed(face)) for face in ff],yellow,2)
    tube('SoleInsetBorder'+str(s),[(x+xx*.79,-87,60+zz*.80) for xx,zz in outline],1.1,groove,True)
    for k,z in enumerate([39,50,62,74,85]):
        w=24 if k in [1,2,3] else 20
        tube('SoleGroove'+str(s)+'_'+str(k),[(x-w,-87,z),(x,-88,z-.7),(x+w,-87,z)],1.65,groove)
        tube('SoleTreadLip'+str(s)+'_'+str(k),[(x-w,-87.3,z+2.8),(x,-88.3,z+2),(x+w,-87.3,z+2.8)],1.4,yellow)
    # Continuous leather strap conforms to the curved shoe, including its lower side.
    band_v=[];band_f=[];bn=48
    for yy in [-28,-17]:
        factor=sqrt(1-((yy+35)/48)**2)
        for j in range(bn):
            a=2*pi*j/bn
            band_v.append((x+(34*factor+.9)*cos(a),yy,57+(39*factor+.9)*sin(a)))
    for j in range(bn):band_f.append((j,j+bn,(j+1)%bn+bn,(j+1)%bn))
    band=mesh('ShoeCreamBand'+str(s),band_v,band_f,cream)
    mod=band.modifiers.new('Leather strap thickness','SOLIDIFY');mod.thickness=1.2
    bx=x+s*34.2
    tube('SideBuckle'+str(s),[(bx,-29,47),(bx,-29,63),(bx,-16,63),(bx,-16,47)],2.5,gold,True)
    tube('BuckleTongue'+str(s),[(bx+s*.6,-23,48),(bx+s*.6,-23,58)],1.1,gold)

# Oversized square-rounded sleeve cuffs behind lavender fists.
for s in [-1,1]:
    o=rings('MintSleeveCuff'+str(s),[(s*56,0,120,19,24),(s*58,0,125,22,26),(s*59,0,157,22,25),(s*54,0,163,18,23)],mint,exponent=2.8)
    uv('CuffRivet'+str(s),(s*82,-5,141),(2.2,3.4,3.4),gold)
    o=rings('RoundedMitten'+str(s),[(s*43,-49,111,16.5,17),(s*45,-50,117,30.8,25),(s*46,-51,139,37.4,29),(s*46,-48,161,34.1,28),(s*43,-45,176,23.1,19),(s*43,-44,178,7.7,8)],mittenmat,exponent=2.55)
    colors=o.data.color_attributes.new(name='MittenGradient',type='FLOAT_COLOR',domain='POINT')
    for vert,entry in zip(o.data.vertices,colors.data):
        t=max(0,min(1,(vert.co.z-114)/43))
        t=t*t*(3-2*t)
        srgb=tuple(a*(1-t)+b*t for a,b in zip((.57,.42,.48),(.56,.68,.74)))
        entry.color=(*[linear(c) for c in srgb],1)
    tube('CuffSeam'+str(s),[(s*72,-15,126),(s*75,-17,142),(s*70,-16,159)],1.1,leaflight)
leaf('MittenLeaf',(-38,-79,133),(-57,-81,153),8,leafgreen,True,2)
for i,(x,z) in enumerate([(65,164),(69,156)]):uv('MittenTinySpot'+str(i),(x,-68,z),(1.7,1.3,2.3),earin)

# Flattened pear-shaped porcelain face, cheeks and ears.
rings('FaceSculpt',[(0,0,166,18,22),(0,-1,171,42,36),(0,-1,184,60,47),(0,0,205,72,55),(0,2,226,76,56),(0,3,238,59,44),(0,4,246,30,25),(0,4,250,5,7)],skin,n=64,exponent=2.2,sub=2)
for s in [-1,1]:
    uv('RoundEar'+str(s),(s*77,1,224),(16,14,23),skin)
    uv('EarHollow'+str(s),(s*83,-9,224),(8,4,15),earin)
    uv('EarInnerLight'+str(s),(s*82,-11,222),(5.5,2.3,10),skin)
    cheek=uv('BlushCheek'+str(s),(s*43,-39.5,190),(18,4.2,12),blush)
    cheek.rotation_euler[2]=s*.64
    uv('DotEye'+str(s),(s*20,-55.3,201),(7.2,3.5,8.0),eye)
    uv('EyeGlaze'+str(s),(s*20-1.5,-58.5,203),(1.4,.6,1.6),leaflight)
    tube('TinyBrow'+str(s),[(s*16,-56.4,214),(s*23,-55.7,215)],1.2,dark)
for i,(x,z,r) in enumerate([(-7,202,1.6),(0,201,1.9),(7,201,1.4),(-5,195,1.4),(4,195,1.6)]):
    uv('FaceFreckle'+str(i),(x,-56.5,z),(r,1,r),dark,24,16)
uv('Nose',(0,-57,192),(3.0,2.8,2.3),earin)
tube('MouthFineCrease',[(-4.2,-51.4,184.6),(0,-52.5,185.5),(4.2,-51.4,184.6)],.7,earin)
tube('LittleMouth',[(-3.7,-52.1,183.6),(0,-53.3,184.4),(3.7,-52.1,183.6)],1.1,ivory)
uv('LowerLip',(0,-51.7,181.5),(2.9,1.3,1.25),skin,24,12)

# Golden straps wrap around the shoulders into the back basket.
for s in [-1,1]:
    tube('BasketShoulderRope'+str(s),[(s*26,-18,172),(s*44,0,184),(s*59,29,178),(s*52,57,164),(s*40,65,142)],3.7,goldlight)
    for k in range(8):
        z=151+k*3
        uv('RopeFiber'+str(s)+'_'+str(k),(s*(52+(z-151)*.12),49+(z-151)*.15,z),(3.8,3.5,1.3),gold)

# Open half-bowl basket with a deliberately visible woven surface.
v=[];f=[];N=64;R=13
for k in range(R+1):
    ph=.035+(pi/2-.035)*k/R
    for j in range(N):
        a=2*pi*j/N
        v.append((48*sin(ph)*cos(a),61+27*sin(ph)*sin(a),176-45*cos(ph)))
for k in range(R):
    for j in range(N):
        q=k*N+j;nn=k*N+(j+1)%N;f.append((q,nn,nn+N,q+N))
basket=mesh('BasketWovenBowl',v,f,gold)
sol=basket.modifiers.new('Basket shell','SOLIDIFY');sol.thickness=2.5
for k in range(1,10):
    ph=.16+k*.14
    tube('BasketHorizontalWeave'+str(k),[(49*sin(ph)*cos(2*pi*j/36),61+28*sin(ph)*sin(2*pi*j/36),176-45*cos(ph)) for j in range(36)],1.7,goldlight,True)
for j in range(28):
    a=2*pi*j/28
    pts=[]
    for k in range(15):
        ph=.07+(pi/2-.07)*k/14;aa=a+.045*sin(k*pi)
        pts.append((49.5*sin(ph)*cos(aa),61+28.5*sin(ph)*sin(aa),176-45*cos(ph)))
    tube('BasketVerticalWeave'+str(j),pts,1.5,goldlight)
tube('BasketBraidedRim',[(49*cos(2*pi*j/48),61+28*sin(2*pi*j/48),177+1.5*sin(j*pi/2)) for j in range(48)],4,goldlight,True)
for s in [-1,1]:tube('BasketLoopHandle'+str(s),[(s*42,59,175),(s*57,62,185),(s*57,71,192),(s*47,76,182)],3,goldlight)
uv('BasketRoseFruit',(-22,67,181),(18,18,23),mush)
uv('BasketBlueFruit',(15,67,186),(22,19,25),aqua)
uv('BasketDarkFruit',(34,54,180),(14,15,18),maroon)
leaf('FruitLeaf',(-23,67,199),(-33,65,211),6,leafgreen,True,2,normal=(0,1,0))
tube('FruitStem',[(14,67,205),(12,67,211)],1.8,leafdark)

# The garden enclosed by the clear cap: moss mound, pink mushroom and small sprouts.
uv('InteriorMossMound',(0,8,242),(64,48,19),leafgreen)
for i,(x,y,z,sc) in enumerate([(-47,-10,251,10),(43,8,251,11),(-23,26,253,12),(22,-20,248,8)]):
    uv('MossCushion'+str(i),(x,y,z),(sc,sc*.8,sc*.5),leafgreen)
rings('MushroomStem',[(2,4,249,12,12),(3,5,256,15,12),(4,5,279,10,10),(2,5,292,15,13)],cream,sub=2)
# Bell-shaped cap with an overhanging rim, irregular lobes and gentle pointed top.
v=[];f=[];N=80
cap_profile=[(282,44),(284,53),(289,54),(299,45),(311,38),(323,26),(331,12),(334,2)]
for k,(z,r) in enumerate(cap_profile):
    for j in range(N):
        a=2*pi*j/N; rr=r*(1+.025*sin(5*a)+.018*cos(3*a))
        v.append((rr*cos(a)-3,rr*.8*sin(a)+5,z+1.4*sin(3*a)*(1-k/len(cap_profile))))
for k in range(len(cap_profile)-1):
    for j in range(N):
        q=k*N+j;b=k*N+(j+1)%N;f.append((q,b,b+N,q+N))
f.append(tuple(reversed(range(N))));f.append(tuple((len(cap_profile)-1)*N+j for j in range(N)))
mesh('RoseMushroomCap',v,f,mush,1)
uv('CapUnderside',(-3,5,283),(49,38,4),under)
for j in range(20):
    a=2*pi*j/20
    tube('MushroomGill'+str(j),[(12*cos(a),5+10*sin(a),281),(31*cos(a),5+24*sin(a),280),(46*cos(a),5+35*sin(a),283)],.65,cream)
for i,(loc,scale,angle) in enumerate([((-27,-21,306),(12,2.3,10),-.45),((17,-13,317),(10,2,6),.40),((36,20,299),(8,3,6),0),((-14,24,322),(7,3,5),0)]):
    o=uv('MushroomPaleSpot'+str(i),loc,scale,aqua);o.rotation_euler[1]=angle
tube('InteriorSproutStem',[(-54,-1,249),(-63,0,267),(-65,1,283)],2.2,cream)
uv('InteriorGreenBud',(-65,1,285),(9,7,10),leafgreen)
leaf('InteriorSproutLeaf',(-60,0,266),(-47,-1,279),5,leafgreen)
leaf('InteriorLowLeafLeft',(-29,-8,253),(-51,-20,266),8,leafgreen,True,3)
leaf('InteriorLowLeafRight',(28,-5,253),(52,-7,268),9,leafgreen,True,3)
for i,(x,y) in enumerate([(-30,-24),(31,-24),(43,3)]):
    uv('GardenSeed'+str(i),(x,y,255),(3,2.5,2),goldlight,20,12)
uv('LittleGardenStone',(46,-8,252),(11,9,7),cream)
tube('LittleGardenMushroomStem',[(45,15,249),(47,15,266)],3,cream)
uv('LittleGardenMushroomCap',(47,15,268),(12,10,5),aqua)

# Crystal helmet: fully custom lower rim, heart-like central rise, asymmetrical waves.
N=96
def bottom(a):
    x=cos(a); front=max(0,-sin(a))
    return 234 + front**5*(25*math.exp(-(x/.23)**2)-11*math.exp(-((abs(x)-.52)/.22)**2)) + 3*cos(3*a)
shell_profiles=[(1,0), (1.015,.10),(1.005,.24),(.965,.43),(.88,.64),(.72,.81),(.49,.93),(.23,.985),(.025,1)]
v=[];f=[]
for rad,t in shell_profiles:
    for j in range(N):
        a=2*pi*j/N; low=bottom(a)
        v.append((105*rad*cos(a),4+84*rad*sin(a),low+(357-low)*t))
for k in range(len(shell_profiles)-1):
    for j in range(N):
        q=k*N+j;b=k*N+(j+1)%N;f.append((q,b,b+N,q+N))
f.append(tuple((len(shell_profiles)-1)*N+j for j in range(N)))
shell=mesh('TransparentWavyHelmet',v,f,glass,1)
shell['design_note']='Low alpha clear PBR shell retains visibility of miniature mushroom garden. Single outer layer avoids doubled alpha.'
tube('ThickWavyGlassLip',[(105*cos(2*pi*j/64),4+84*sin(2*pi*j/64),bottom(2*pi*j/64)) for j in range(64)],5.0,rim,True,3)
tube('SecondRolledGlassLip',[(102*cos(2*pi*j/64),4+81*sin(2*pi*j/64),bottom(2*pi*j/64)+6) for j in range(64)],2.1,rim,True,3)
tube('LowerRimFineReflection',[(105*cos(a),4+85*sin(a),bottom(a)+1.5) for a in [pi+pi*j/24 for j in range(25)]],.65,gleam)
# Small photographed reflections lie on the actual curved glass, with tapered ends.
def glass_surface(a,t,offset=.9):
    rr=shell_profiles[-1][0]
    for i in range(len(shell_profiles)-1):
        r0,t0=shell_profiles[i];r1,t1=shell_profiles[i+1]
        if t0 <= t <= t1:
            q=(t-t0)/(t1-t0);rr=r0*(1-q)+r1*q;break
    lo=bottom(a)
    return ((105*rr+offset)*cos(a),4+(84*rr+offset)*sin(a),lo+(357-lo)*t)
def glass_arc(name,a0,a1,t0,t1,width,material):
    vv=[];ff=[];ns=20
    for i in range(ns+1):
        q=i/ns;a=a0+(a1-a0)*q;t=t0+(t1-t0)*q
        w=width*(sin(pi*q)**.7+.008)
        for side in [-1,0,1]:vv.append(glass_surface(a+side*w,t))
    for i in range(ns):
        for j in range(2):
            k=i*3+j;ff.append((k,k+1,k+4,k+3))
    return mesh(name,vv,ff,material)
glass_arc('LeftGlassReflectionHalo',3.91,4.06,.24,.76,.029,gleam)
glass_arc('LeftGlassReflectionCore',3.91,4.06,.28,.72,.011,reflection)
glass_arc('RightGlassReflectionHalo',5.47,5.28,.34,.78,.026,gleam)
glass_arc('RightGlassReflectionCore',5.47,5.28,.38,.75,.010,reflection)
glass_arc('UpperGlassReflection',4.10,4.39,.91,.95,.009,reflection)
for i,(a,t,wa,ht) in enumerate([(4.16,.62,.016,.016),(5.13,.67,.022,.013),(5.32,.55,.010,.009),(4.25,.49,.009,.007),(4.96,.84,.014,.010)]):
    vv=[glass_surface(a,t,1.15)]
    for j in range(20):
        ang=2*pi*j/20;vv.append(glass_surface(a+wa*cos(ang),t+ht*sin(ang),1.15))
    ff=[(0,j+1,(j+1)%20+1) for j in range(20)]
    mesh('GlassReflectionDot'+str(i),vv,ff,reflection)

# Three fleshy aqua leaves sprout directly from the glass crown.
uv('SproutCrown',(0,3,357),(16,12,7),aqua)
leaf('CrownLeafLeft',(-2,2,355),(-26,0,389),10,aqua,False,6,normal=(0,-1,0))
leaf('CrownLeafRight',(1,1,356),(26,2,388),13,aqua,False,7,normal=(0,-1,0))
leaf('CrownLeafRear',(0,7,357),(5,25,382),9,aqua,False,5,normal=(0,1,0))

# Keep source meshes and component names available to the editing workflow.
for ob in bpy.context.scene.objects:
    if ob.name.startswith(P): ob['figure']='transparent_mushroom_gardener_07'
