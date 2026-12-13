"""Isolated Blender audit. Use the full, immutable order export as input."""
from pathlib import Path
import bpy,json,traceback
from mathutils.bvhtree import BVHTree
from mathutils import Vector
I=Path(__file__).resolve().parent
def inspect_model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(I/'full.glb'))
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
    for ga,gb in combinations:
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
    closed={}
    from collections import Counter
    for key in ['TransparentWavyHelmet','LeafSaucer']:
        names=[n for n in parents if key in n]
        if not names:raise RuntimeError(key)
        ids={};triangles=0;edges=Counter();vol=0;skipped=0
        for n in names:
            v=points[n]
            coords=[tuple(round(s,4) for s in p) for p in v]
            indices=[ids.setdefault(t,len(ids)) for t in coords]
            for i,j,k in faces[n]:
                a,b,c=indices[i],indices[j],indices[k]
                if len({a,b,c})<3:
                    skipped+=1;continue
                edges.update([(a,b),(b,c),(c,a)])
                triangles+=1
                vol+=v[i].dot(v[j].cross(v[k]))/6
        closed[key]=dict(names=names,weldedVertices=len(ids),triangles=triangles,degenerate=skipped,
            unmatchedDirectedEdges=sum(1 for (a,b),n in edges.items() if n!=1 or edges[b,a]!=1),volume=round(vol,3))
    details={}
    for tag,support in [
        ('calf red diagonal',['supporting long boot','supporting outer calf wing']),
        ('left stocking red trace',['left thigh high stocking','left soft kneecap','supporting long boot','supporting upper boot blade']),
        ('raised boot shin scarlet',['raised boot calf','right curved stocking']),
        ('raised scarlet heel counter',['raised shoe vamp','raised stiletto heel','raised boot ankle blade'])]:
        name='HERO '+tag
        surface=['HERO '+s for s in support]
        if name not in points:continue
        d=sorted(min(bvh[m].find_nearest(p)[3] for m in surface) for p in points[name])
        details[tag]=dict(checkedAgainst=surface,nearest=round(d[0],4),median=round(d[len(d)//2],4),p95=round(d[int(.95*len(d))],4),maxDistance=round(d[-1],4),
            trianglePairs=sum(len(bvh[m].overlap(bvh[name])) for m in surface))
    return dict(detailSupport=details,unit='0.001 scene unit',objects=len(parents),contact=contact,intersections=collisions,shells=closed)
try:
    Path('assembly.json').write_text(json.dumps(inspect_model(),indent=2),'utf8')
except BaseException:
    Path('diagnostic.txt').write_text(traceback.format_exc()[:14000],'utf8')
    raise
