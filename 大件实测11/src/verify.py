"""Fresh Blender process. Reopen GLB, intersect it at real camera pixels. No photographs or validation truth accessible."""
from pathlib import Path
import bpy,json,time,traceback,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
I=Path(__file__).resolve().parent
W=Path.cwd()
def verify():
 st=time.time()
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(I/'model.glb'),merge_vertices=False)
 bpy.context.view_layer.update()
 order=json.loads((I/'cameras.json').read_text())
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1
 obj=objs[0];mesh=obj.data
 v=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',v.ravel())
 T=np.array(obj.matrix_world);v=(v@T[:3,:3].T+T[:3,3])*order['mm_per_asset_m']
 f=np.empty((len(mesh.loop_triangles),3),'i');mesh.loop_triangles.foreach_get('vertices',f.ravel())
 corners=np.empty_like(f);mesh.loop_triangles.foreach_get('loops',corners.ravel())
 attr=mesh.color_attributes[0]
 rgb=np.empty((len(attr.data),4),'f');attr.data.foreach_get('color_srgb',rgb.ravel())
 tri=rgb[f if attr.domain=='POINT' else corners,:3].astype('f')*255.
 normals=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('normal',normals.ravel())
 normals=normals@T[:3,:3].T
 tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
 def render(cam,centered):
  R=np.array(cam['R']);t=np.array(cam['t0' if centered else 't']);K=np.array(cam['K']).reshape((3,3))
  cv=v@R.T+t;uv=cv@K.T
  uv=uv[:,:2]/uv[:,2:]
  lo=np.maximum(0,np.floor(uv.min(0)).astype(int)-15)
  hi=np.minimum([640,480],np.ceil(uv.max(0)).astype(int)+16)
  y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]].reshape(2,-1)
  rays=np.c_[x,y,np.ones(len(y))]@np.linalg.inv(K).T
  if 'dist' in cam:
   k1,k2,_,_,k3=cam['dist'];original=rays[:,:2].copy()
   for _ in range(7):
    rad=(rays[:,:2]**2).sum(1)
    rays[:,:2]=original/(1+rad*(k1+rad*(k2+rad*k3)))[:,None]
  rays=rays@R
  C=Vector(-R.T@t)
  hit=[]
  for i,ray in enumerate(rays):
   where,normal,j,distance=tree.ray_cast(C,Vector(ray))
   if j is not None:hit.append((i,j,*where))
  h=np.asarray(hit);ids=h[:,0].astype(int);tr=h[:,1].astype(int)
  points=h[:,2:];a,b,c=v[f[tr]].transpose(1,0,2)
  X=b-a;Y=c-a;Z=points-a
  cross=np.cross(X,Y)
  dot=lambda x,y:(x*y).sum(1)
  denom=dot(cross,cross)
  beta=dot(np.cross(Z,Y),cross)/denom
  gamma=dot(np.cross(X,Z),cross)/denom
  w=np.c_[1-beta-gamma,beta,gamma]
  rgb=(tri[tr]*w[:,:,None]).sum(1).round().clip(0,255).astype('uint8')
  normal=(normals[f[tr]]*w[:,:,None]).sum(1)@R.T
  normal/=np.maximum(.0001,np.linalg.norm(normal,axis=1,keepdims=True))
  out=np.zeros((480,640),'f');iy=y[ids];ix=x[ids]
  out[iy,ix]=points@R[2]+t[2]
  rgbout=np.zeros((480,640,3),np.uint8);rgbout[iy,ix]=rgb
  nmout=np.zeros((480,640,3),'f');nmout[iy,ix]=normal
  return out,rgbout,nmout
 depths=[];base=[];colors=[];norms=[]
 for cam in order['cameras']:
  d,c,n=render(cam,False)
  base.append(render(cam,True)[0] if order.get("double_check") else d)
  depths.append(d);colors.append(c);norms.append(n)
 assert len(depths)==6 and np.isfinite(depths).all()
 np.savez_compressed(W/'observed.npz',depth=depths,centered=base,rgb=colors,normals=norms)
 data=dict(id=order['id'],readback_vertices=len(v),faces=len(f),color=attr.name,extents_mm=(v.max(0)-v.min(0)).tolist(),time_s=time.time()-st)
 (W/'verify.json').write_text(json.dumps(data,indent=2))
try:verify()
except BaseException:
 (W/'error.txt').write_text(traceback.format_exc()[:3500],'utf8');raise
