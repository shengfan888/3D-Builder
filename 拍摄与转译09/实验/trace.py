"""Geometry-only line of sight study. Run inside an isolated Blender subprocess."""
from pathlib import Path
import bpy,math,numpy as np,json,traceback
from mathutils.bvhtree import BVHTree
from mathutils import Vector
I=Path(__file__).resolve().parent
def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(I/'asset.glb'))
    bpy.context.view_layer.update()
    verts=[];fs=[];names=[];owners=[];faceids=[];v0=0
    for key in ['PLINTH','BLUE','DOME','HERO','REGALIA']:
        for o in sorted(bpy.data.objects[key].children_recursive,key=lambda a:a.name):
            if o.type!='MESH':continue
            mesh=o.data
            a=np.zeros(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',a)
            b=np.zeros(len(mesh.loop_triangles)*3,np.int32);mesh.loop_triangles.foreach_get('vertices',b)
            if not len(b):continue
            mat=np.array(o.matrix_world);v=(a.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*1000.
            faceids.append(np.full(len(b)//3,len(names),dtype=np.int32));names.append(o.name);owners.append(key)
            verts.append(v);fs.append(b.reshape(-1,3)+v0);v0+=len(v)
    f=np.vstack(fs);v=np.vstack(verts);ids=np.concatenate(faceids)
    print('triangles',len(f),flush=True)
    assert len(f)==829972
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    tri=v[f];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(n,axis=1)
    n=n/np.maximum(1e-15,area[:,None])
    rng=np.random.default_rng(90413)
    filters={
       'main_face':('HERO sculpted face and jaw',),
       'main_eyes':('HERO garnet iris','HERO eye pupil','HERO upper eyelid','HERO iris ember','HERO eye white'),
       'hair':('HERO hair crown','HERO sculpted fringe','HERO cheek framing','HERO temple layered'),
       'hand':('HERO right separated','HERO right glove palm'),
       'sleeves':('Sleeve | folded over arm','Sleeve | turned lining'),
       'ribbons':('V-tail | long','V-tail | short'),
       'lifted_foot':('HERO raised shoe vamp','HERO raised stiletto heel','HERO raised scarlet heel'),
       'rear_heel':('HERO raised scarlet heel','HERO raised stiletto heel'),
       'blue_face':('BLUE_sculpted continuous face','BLUE_closed right','BLUE_left visible'),
       'blue_expression':('BLUE_closed right','BLUE_left visible','BLUE_forehead indigo','BLUE_left iris','BLUE_right closed'),
       'blue_hands':('BLUE_left individual fingertip','BLUE_right individual fingertip'),
       'butterfly':('BLUE_butterfly',),
       'basket':('DOME07_BasketHorizontal','DOME07_BasketVertical','DOME07_BasketBraided','DOME07_BasketRose','DOME07_BasketBlue'),
       'canopy':('DOME07_TransparentWavyHelmet',),
       'soles':('DOME07_YellowSole',),
       'saucer':('DOME07_LeafSaucer',),
       'plinth':('Print | carmine','Print | raised carmine',)}
    sets={'body':np.array([k!='PLINTH' for k in owners])}
    for k,t in filters.items():sets[k]=np.array([s.startswith(t) for s in names])
    points=[];group=[];normals=[];counts={}
    for key,ok in sets.items():
        ix=np.flatnonzero(ok[ids]&(area>1e-7))
        if not len(ix):raise ValueError(key)
        count=24000 if key=='body' else 1400
        idx=rng.choice(ix,count,p=area[ix]/area[ix].sum())
        u=rng.random((count,2));u[u.sum(axis=1)>1]=1-u[u.sum(axis=1)>1]
        pos=tri[idx,0]+u[:,0:1]*(tri[idx,1]-tri[idx,0])+u[:,1:]*(tri[idx,2]-tri[idx,0])
        points.append(pos);group.extend([key]*count);normals.append(n[idx])
        counts[key]=count
    points=np.vstack(points);normals=np.vstack(normals)
    views=[]
    def add(label,yaw,el,dist=1650):
        a,b=map(math.radians,[yaw,el])
        c=np.array([math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)])*dist+[0,0,400]
        views.append((label,yaw,el,dist,*c))
    for tag,p in json.loads((I/'angles.json').read_text('utf8')).items():add('ref'+tag,*p[:3])
    for el in (5,25,40,60,75):
        for yaw in range(0,360,15):add(str(yaw)+'_'+str(el),yaw,el)
    visible=np.zeros((len(views),len(points)),np.bool_)
    cosines=np.zeros(visible.shape,np.float32)
    objects=[Vector(p) for p in points]
    for j,row in enumerate(views):
        color=np.array(row[-3:]);dirs=color-points;lens=np.linalg.norm(dirs,axis=1);dirs/=lens[:,None]
        cosines[j]=np.abs((normals*dirs).sum(axis=1))
        for i in np.flatnonzero(cosines[j]>=.25):
            delta=Vector(dirs[i])
            visible[j,i]=tree.ray_cast(objects[i]+delta*.025,delta,float(lens[i]))[0] is None
        if j%20==0:print('view',j,flush=True)
    np.savez('traces.npz',pos=points,groups=np.array(group),normals=normals,seen=visible,cosine=cosines)
    Path('poses.json').write_text(json.dumps(dict(counts=counts,views=views),indent=2),'utf8')
try:run()
except BaseException:
    Path('issue.txt').write_text(traceback.format_exc()[:5000],'utf8')
    raise
