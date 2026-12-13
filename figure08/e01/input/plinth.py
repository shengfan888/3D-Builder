"""Display plinth. All graphics are locally drawn geometry."""
import bpy,math
from math import sin,cos
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon
def mat(title,h,metal=.25,r=.36):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    c=tuple(s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4 for s in c)+(1,)
    m=bpy.data.materials.new('Plinth | '+title)
    m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    for i,v in [('Base Color',c),('Metallic',metal),('Roughness',r)]:b.inputs[i].default_value=v
    b.inputs['Specular IOR Level'].default_value=.22 if title=='Soft touch carbon' else .32
    return m
g=mat('Soft touch carbon','101015',.34,.41)
rs=mat('Oxide red','741128',.31,.41)
strip=mat('Smoked aluminium','26262A',.58,.33)
logo=mat('Cool graphite','353742',.28,.49)
cherry=mat('Insignia','A52C3E',.24,.405)
def mesh(label,v,f,m):
    data=bpy.data.meshes.new(label)
    data.from_pydata(v,[],f);data.update()
    o=bpy.data.objects.new(label,data)
    bpy.context.collection.objects.link(o);data.materials.append(m)
    return o
# Eight facets read from the two rear views and front corners.
outline=[(22,-377),(243,-264),(319,-39),(243,207),(-16,292),(-242,208),(-316,-38),(-225,-268)]
def deck(name,z0,z1,size1,size2,r,m):
    n=len(outline)
    v=[(x*k,y*k,z) for k,z in ((size1,z0),(size2,z1)) for x,y in outline]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,v,f,m)
    b=o.modifiers.new('Soft machined edge','BEVEL')
    b.width=r;b.segments=4;b.harden_normals=True
    o.modifiers.new('Flat panels','WEIGHTED_NORMAL')
deck('Octagon | ruby footing',-78,-54,.974,1,3.0,rs)
deck('Octagon | dividing rim',-55.5,-51,.998,1.001,1.3,strip)
deck('Octagon | display',-52,0,1,1.006,4.4,g)
def mark(name,cx,cy,w,h,angle,paths,m,height=.045):
    v=[];f=[]
    for path in paths:
        coords=[V((w*u+.15*h*(1-v0),h*(1-v0),0)) for u,v0 in path]
        off=len(v)
        for a,b,c in coords:
            v.append((cx+a*cos(angle)-b*sin(angle),cy+b*cos(angle)+a*sin(angle),height))
        for tri in tessellate_polygon([coords]):
            idx=list(tri) if isinstance(tri[0],int) else [coords.index(t) for t in tri]
            a,b,c=[coords[i] for i in idx]
            if (b-a).cross(c-a).z<0:idx.reverse()
            f.append(tuple(i+off for i in idx))
    return mesh(name,v,f,m)
rog=[
 [(0,0),(.244,0),(.313,.18),(.221,.534),(.341,1),(.204,1),(.082,.42),(.178,.42),(.218,.211),(.20,.17),(.074,.17),(.074,.73),(0,1)],
 [(.336,.03),(.579,.03),(.644,.19),(.644,.87),(.584,1),(.339,1),(.301,.845),(.301,.19),(.386,.245),(.39,.775),(.532,.775),(.556,.7),(.556,.235),(.532,.21),(.391,.21)],
 [(.693,0),(.995,0),(.924,.193),(.773,.193),(.747,.25),(.747,.71),(.785,.8),(.911,.8),(.911,.613),(.823,.613),(.791,.425),(1,.425),(1,1),(.715,1),(.66,.804),(.66,.19)]]
mark('Print | ROG graphite',-234,-138,390,99,.108,rog,logo)
mark('Print | ROG graphite rear',-218,71,379,102,.108,rog,logo)
def lettering(text,x,y,w,h,angle,m,z=.045):
    d=bpy.data.curves.new(text,'FONT')
    d.body=text;d.align_x='LEFT';d.align_y='BOTTOM_BASELINE'
    d.size=h;d.space_character=1.07;d.shear=.237;d.resolution_u=3
    o=bpy.data.objects.new('Imprint | '+text,d);bpy.context.collection.objects.link(o)
    o.location=(x,y,z);o.rotation_euler[2]=angle;d.materials.append(m)
    bpy.context.view_layer.update()
    o.scale.x=w/max(.01,o.dimensions.x)*cos(angle)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.convert(target='MESH');o.select_set(False)
lettering('REPUBLIC OF GAMERS',-244,-27,428,41,.108,logo)
lettering('REPUBLIC OF GAMERS',-239,13,387,36,.108,logo)
eye=[
 [(0,.927),(.255,.867),(.338,.686),(.52,.39),(.732,.17),(.998,.016),(.845,.213),(.686,.301),(.53,.472),(.392,.711),(.332,.91),(.5,1),(.278,.976)],
 [(.361,.838),(.531,.583),(.76,.405),(.916,.314),(.875,.48),(.714,.606),(.559,.77),(.77,.733),(.891,.562),(.86,.726),(.758,.857),(.498,.891)],
 [(.375,.895),(.607,.926),(.746,.897),(.664,.961),(.497,.957)]]
mark('Print | raised carmine crest',-1,-281,86,74,.328,eye,cherry,.46)
mark('Print | carmine lettering',91,-249,76,39,.328,rog,cherry,.46)
lettering('Z S H',87,-208,40,14,.328,cherry,.46)
mark('Print | square chop',166,-224,25,49,.328,[
 [(0,0),(1,0),(1,.11),(.22,.11),(.22,.9),(1,.9),(1,1),(0,1)],
 [(.45,.23),(1,.23),(1,.33),(.65,.33),(.65,.47),(1,.47),(1,.78),(.395,.78),(.395,.68),(.8,.68),(.8,.57),(.45,.57)]],cherry,.46)
