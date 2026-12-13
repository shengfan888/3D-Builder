"""Isolated Blender audit. Use the full, immutable order export as input."""
from pathlib import Path
import bpy,json,traceback
from mathutils.bvhtree import BVHTree
from mathutils import Vector
I=Path(__file__).resolve().parent
def inspect_model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(I/'Figures07.glb'))
    bpy.context.view_layer.update()
    groups=['PLINTH','BLUE','DOME','HERO','REGALIA']
    points={};bounds={};faces={};bvh={};parents={}
    for group in groups:
        for o in bpy.data.objects[group].children_recursive:
            if o.type!='MESH':continue
            n=o.name;v=[(o.matrix_world@p.co)*1000 for p in o.data.vertices];mesh=o.data
            f=[tuple(t.vertices) for t in mesh.loop_triangles]
            if not v or not f:continue
            parents[n]=group
            points[n]=v;faces[n]=f;bounds[n]=[(min(p[i] for p in v),max(p[i] for p in v)) for i in range(3)]
            bvh[n]=BVHTree.FromPolygons(v,f,all_triangles=True,epsilon=0)
    def combine(group):
        vs=[];fs=[]
        for name in parents:
            if parents[name]!=group:continue
            start=len(vs)
            vs.extend(points[name]);fs.extend([(i+start,j+start,k+start) for i,j,k in faces[name]])
        return BVHTree.FromPolygons(vs,fs,all_triangles=True,epsilon=0)
    base=combine('PLINTH')
    contact={}
    for name,g in parents.items():
        if g=='PLINTH' or bounds[name][2][0]>5:continue
        values=[]
        for p in points[name]:
            if p.z>5:continue
            hit=base.ray_cast((p.x,p.y,10),(0,0,-1),200)[0]
            if hit is not None:values.append(p.z-hit.z)
        contact[name]={'minZ':round(bounds[name][2][0],4),'gap':round(min(values),4) if values else None,'sampled':len(values),'intersectingTrianglePairs':len(base.overlap(bvh[name]))}
    combinations=[('HERO','DOME'),('REGALIA','BLUE'),('REGALIA','DOME'),('HERO','BLUE')]
    collisions={};touch={k:[] for k in parents}
    for ga,gb in combinations+[(g,g) for g in groups if g!='PLINTH']+[('HERO','REGALIA')]:
        key=ga+'/'+gb
        details=[]
        for a in (k for k,v in parents.items() if v==ga):
            for b in (k for k,v in parents.items() if v==gb):
                if ga==gb and b<=a:continue
                if any(la>hb or lb>ha for (la,ha),(lb,hb) in zip(bounds[a],bounds[b])):continue
                inter=bvh[a].overlap(bvh[b])
                if inter:
                    touch[a].append(b);touch[b].append(a)
                    if (ga,gb) in combinations:details.append([a,b,len(inter)])
        if (ga,gb) in combinations:collisions[key]=details
    detached={}
    for n,g in parents.items():
        if g=='PLINTH' or touch[n]:continue
        if not any(tag in n.lower() for tag in ['crown','eye','fingertip','garter','bow','boot','top','sprout','ear','knee','thigh','mouth','knot','tail','wing','upper lid','sleeve','cheek','jaw','heel','neck']):continue
        nearby=[]
        for name in parents:
            if name==n:continue
            lo=max(max(la-hb,lb-ha) for (la,ha),(lb,hb) in zip(bounds[n],bounds[name]))
            if lo>12:continue
            dist=min((bvh[name].find_nearest(p)[3] for p in points[n]),default=999)
            nearby.append((round(dist,3),name))
        if nearby:detached[n]=sorted(nearby)[:2]
    return dict(unit='0.001 scene unit',objects=len(parents),contact=contact,intersections=collisions,looseCandidates=detached)
try:
    Path('assembly.json').write_text(json.dumps(inspect_model(),indent=2),'utf8')
except BaseException:
    Path('diagnostic.txt').write_text(traceback.format_exc()[:14000],'utf8')
    raise
