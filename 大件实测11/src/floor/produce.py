"""Run only inside production06.Box, one subject and one information condition at a time."""
import bpy, bmesh, json, time, traceback, numpy as np
from pathlib import Path
I=Path(__file__).resolve().parent
W=Path.cwd()
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-10)
def rig(ev):
 R,t,K,X=[ev[k] for k in ['R','t','K','center']]
 cameras=-np.einsum('nji,nj->ni',R,t)
 dirs=unit(np.einsum('nji,nj->ni',R,np.einsum('nij,nj->ni',np.linalg.inv(K),np.c_[X,np.ones(len(X))])))
 line=np.eye(3)-dirs[:,:,None]*dirs[:,None,:]
 center=np.linalg.solve(line.sum(0),np.einsum('nij,nj->i',line,cameras))
 dist=(R@center+t)[:,2]
 scale=float(np.median(ev['size']*dist/K[:,0,0]))
 z=unit((-R[:,1]).mean(0))
 x=unit(np.cross(center-cameras[0],z))
 axes=np.column_stack((x,np.cross(z,x),z))
 A=R@axes;T=(R@center+t)/scale
 KT=K@np.concatenate((A,T[:,:,None]),axis=2)
 assert np.linalg.det(axes)>.99
 return center,axes,scale,KT.astype('f'),((cameras-center)@axes/scale).astype('f')
def screen(x,y,z,m):
 d=m[2,0]*x+m[2,1]*y+m[2,2]*z+m[2,3]
 u=(m[0,0]*x+m[0,1]*y+m[0,2]*z+m[0,3])/d
 v=(m[1,0]*x+m[1,1]*y+m[1,2]*z+m[1,3])/d
 return np.clip(u,.01,406.99),np.clip(v,.01,406.99),d
def sample(img,u,v):
 i=u.astype(np.int32);j=v.astype(np.int32)
 a=u-i.astype('f');b=v-j.astype('f')
 if img.ndim==3:a=a[:,None];b=b[:,None]
 return (img[j,i]*(1-a)+img[j,i+1]*a)*(1-b)+(img[j+1,i]*(1-a)+img[j+1,i+1]*a)*b
def carve(ev,P,scale):
 # Signed distance is positive inside. The second/third tightest silhouettes reject isolated segmentation errors.
 focal=ev['K'][:,0,0].astype('f')
 masks=ev['sd'];depth=ev.get('depth')
 if depth is not None:depth=(depth/np.float32(scale)).astype('f')
 def field(x,y,z):
  m=np.empty((len(x),len(P)),np.float32)
  if depth is not None:q=np.empty_like(m)
  for j,p in enumerate(P):
   u,v,d=screen(x,y,z,p)
   sd=sample(masks[j],u,v)
   m[:,j]=(sd-.36)*d/focal[j]
   visible=ev['occluder'][j,(v+.5).astype('i'),(u+.5).astype('i')]
   m[:,j]=np.where((sd<0)&(sd>-30)&(visible>0)&(d*scale>visible+12.),3.,m[:,j])
   if depth is not None:
    meas=depth[j,(v+.5).astype('i'),(u+.5).astype('i')]
    # A single reading cannot punch holes. Require three independent supported lines of sight.
    q[:,j]=np.where((meas>0)&(sd>1.2),d-meas,3.)
  m.partition((1,2),axis=1)
  hull=.72*m[:,1]+.28*m[:,2]
  if depth is not None:
   q.partition(2,axis=1)
   hull=np.minimum(hull,(q[:,2]+1.45/scale)*.78)
  floor=(normal_floor[0]*x+normal_floor[1]*y+z)-(intercept/scale)
  return np.minimum(hull,floor)
 N=193 if ev['size'].max()>250 else 145
 vec=np.linspace(-.825,.825,N,dtype='f')
 def calc(a,b,c):
  return np.concatenate([field(vec[i],vec[j],vec[k]) for i,j,k in zip(*(np.array_split(t,max(1,int(np.ceil(len(a)/125000)))) for t in (a,b,c)))])
 ids=np.arange(0,N,3)
 initial=calc(*(x.reshape(-1) for x in np.meshgrid(ids,ids,ids,indexing='ij'))).reshape((len(ids),)*3)
 idx=(np.arange(N)+1)//3
 coarse=initial[np.ix_(idx,idx,idx)]
 band=np.where(abs(coarse)<.077)
 coarse[band]=calc(*band)
 s=coarse.clip(-.06,.06)
 for ax in range(3):
  s=.5*s+.25*(np.roll(s,-1,axis=ax)+np.roll(s,1,axis=ax))
  for j in [0,-1]:assert s.take(j,axis=ax).max()<0,'clipping'
 # Resolve ambiguous checkerboard faces at the zero set before dual contour extraction.
 for _ in range(12):
  changed=0
  for i in range(3):
   z=np.moveaxis(s,i,0)
   m=z>0
   a=m[:,:-1,:-1];b=m[:,1:,:-1];c=m[:,1:,1:];d=m[:,:-1,1:]
   for t,x,y in np.argwhere((a==c)&(b==d)&(a!=b)):
    q=z[t,x:x+2,y:y+2]
    ix=np.unravel_index(np.argmin(abs(q)),q.shape)
    q[ix]=-np.sign(q[ix])*max(.001,abs(q[ix])*1.2);changed+=1
  if not changed:break
 return s,vec
def extract(s,vec):
 # Surface nets. Interpolate all sign crossings and connect each crossed edge to its four incident cells.
 n=len(vec);size=(n-1,)*3
 inside=(s>0);total=np.zeros(size+(3,),np.float32);count=np.zeros(size,np.uint8);sheets=[]
 for axis in range(3):
  b,c=(axis+1)%3,(axis+2)%3
  cross=np.argwhere(np.diff(inside,axis=axis));index=tuple(cross.T)
  near=s[index]
  far=s[tuple((cross+np.eye(3,dtype=np.int32)[axis]).T)]
  q=cross.astype('f');q[:,axis]+=near/(near-far)
  u=[]
  for i,j in ((-1,-1),(0,-1),(0,0),(-1,0)):
   p=cross.copy();p[:,b]+=i;p[:,c]+=j
   z=tuple(p.T)
   total[z]+=q;count[z]+=1;u.append(np.ravel_multi_index(z,size))
  faces=np.stack(u,axis=1)
  faces[near<0]=faces[near<0,::-1]
  sheets.append(faces)
 active=count>0
 cells=np.empty(size,np.int32);cells[active]=np.arange(active.sum())
 vs=total[active]/count[active,None]*(vec[1]-vec[0])+vec[0]
 fs=cells.ravel()[np.concatenate(sheets)]
 return vs,fs
def mesh_object(verts,faces,name):
 mesh=bpy.data.meshes.new(name)
 mesh.from_pydata(verts.tolist(),[],faces.tolist())
 mesh.validate();mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh)
 # Keep the largest connected surface only. Remove isolated trimmings of depth readings.
 unseen=set(bm.verts);best=set()
 while unseen:
  first=unseen.pop();cur=[first];component={first}
  while cur:
   v=cur.pop()
   for e in v.link_edges:
    other=e.other_vert(v)
    if other in unseen:unseen.remove(other);cur.append(other);component.add(other)
  if len(component)>len(best):best=component
 remove=[v for v in bm.verts if v not in best]
 if remove:bmesh.ops.delete(bm,geom=remove,context='VERTS')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY')
 nm=sum(not e.is_manifold for e in bm.edges)
 bm.to_mesh(mesh);bm.free()
 # Taubin passes reduce sampling stair steps. Same parameters for every arm.
 mesh.update();v=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',v.ravel())
 e=np.empty((len(mesh.edges),2),'i');mesh.edges.foreach_get('vertices',e.ravel())
 l=np.r_[e[:,0],e[:,1]];r=np.r_[e[:,1],e[:,0]];deg=np.maximum(np.bincount(l),1)[:,None]
 for f in [.52,-.48]*4+[.45,.45]:
  avg=np.array([np.bincount(l,weights=z[r]) for z in v.T]).T/deg
  v+=f*(avg-v)
 mesh.vertices.foreach_set('co',v.ravel());mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool));mesh.update()
 vn=np.empty_like(v);mesh.vertices.foreach_get('normal',vn.ravel())
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
 return ob,v,vn,nm,len(remove)
def paint(v,n,ev,P,cams):
 rgb=ev['rgb'].astype('f')/255
 w=[];colors=[]
 for j,(p,cam) in enumerate(zip(P,cams)):
  u,t,d=screen(*v.T,p);i=(u+.5).astype('i');k=(t+.5).astype('i')
  z=np.full((408,408),np.inf,'f')
  np.minimum.at(z,(k,i),d)
  near=(d-z[k,i])<.026
  margin=sample(ev['sd'][j],u,t)
  facing=np.maximum(0,(unit(cam-v)*n).sum(1))
  weight=near*facing**5*np.clip((margin+.35)/2.2,0,1)*np.clip(7/d,.5,1.35)**2
  colors.append(sample(rgb[j],u,t))
  w.append(weight)
 w=np.array(w);colors=np.array(colors)
 # Suppress transient highlights and occluded colour outliers. No colour from unseen cameras.
 def avg(w):return np.einsum('iv,ivc->vc',w,colors)/np.maximum(w.sum(0)[:,None],1.e-8)
 base=avg(w)
 deviation=np.linalg.norm(colors-base[None],axis=2)
 new=w/(1+((deviation/.23)**2))
 c=avg(new)
 low=w.sum(0)<.005
 # Unobserved base: nearest covered colour propagated over mesh later.
 c[low]=np.median(base[~low],axis=0)
 return c.clip(0,1),low
def build():
 start=time.time();o=json.loads((I/'job.json').read_text())
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with np.load(I/'evidence.npz',allow_pickle=False) as a:ev={k:a[k] for k in a.files}
 assert ('depth' in ev)==(o['arm'] in 'CT') and len(ev['K'])==32
 ctr,axes,scale,P,cams=rig(ev)
 global normal_floor,intercept
 points=[]
 for i,m in enumerate(ev['occluder']):
  y,x=np.nonzero(m>0)
  eye=(np.c_[x,y,np.ones(len(x))]@np.linalg.inv(ev['K'][i]).T)*m[y,x,None]
  points.append(((eye-ev['t'][i])@ev['R'][i]-ctr)@axes)
 w=np.vstack(points)[::4]
 w=w[(np.linalg.norm(w[:,:2],axis=1)<scale*.76)&(w[:,2]<-scale*.2)&(w[:,2]>-scale*.78)]
 h,bins=np.histogram(w[:,2],bins=np.arange(-scale,0,3.))
 a=np.array([0.,0.,(bins[h.argmax()]+bins[h.argmax()+1])*.5])
 X=np.c_[w[:,:2],np.ones(len(w))]
 for radius in [20.,12.,7.,4.5,3.5]:
  valid=abs(X@a-w[:,2])<radius
  a=np.linalg.lstsq(X[valid],w[valid,2],rcond=None)[0]
 assert valid.sum()>1000 and abs(a[2])<.68*scale and np.linalg.norm(a[:2])<.24
 normal_floor=np.array([-a[0],-a[1],1.]);intercept=a[2]
 o['support_mm']=a.tolist();o['plane_samples']=int(valid.sum())
 s,vec=carve(ev,P,scale)
 assert s.max()>0,"Empty intersection in the shared pose frame"
 v,f=extract(s,vec)
 ob,v,n,nm,removed=mesh_object(v,f,o['id'])
 assert len(v)>500 and nm==0,('mesh topology',len(v),nm)
 c,low=paint(v,n,ev,P,cams)
 mesh=ob.data
 dmm=scale if o['arm'] in 'BCRTLOV' else 100.
 mesh.vertices.foreach_set('co',(v*np.float32(dmm/1000.)).ravel());mesh.update()
 color=mesh.color_attributes.new(name='Observed',type='BYTE_COLOR',domain='POINT')
 rgba=np.c_[c,np.ones(len(c))].astype('f')
 color.data.foreach_set('color_srgb',rgba.ravel())
 mesh.color_attributes.active_color=color
 mat=bpy.data.materials.new('View-weighted RGB');mat.use_nodes=True;nodes=mat.node_tree.nodes
 colorNode=nodes.new('ShaderNodeVertexColor');colorNode.layer_name='Observed'
 bs=nodes.get('Principled BSDF');mat.node_tree.links.new(colorNode.outputs['Color'],bs.inputs['Base Color'])
 bs.inputs['Roughness'].default_value=.78;mesh.materials.append(mat)
 bpy.context.view_layer.objects.active=ob;ob.select_set(True)
 bpy.ops.wm.save_as_mainfile(filepath=str(W/'model.blend'),compress=True)
 bpy.ops.export_scene.gltf(filepath=str(W/'model.glb'),export_format='GLB',export_animations=False,export_apply=True,export_yup=True,export_extras=False,export_cameras=False,export_lights=False,export_attributes=False)
 data=dict(**o,vertices=len(mesh.vertices),faces=len(mesh.polygons),nonmanifold=nm,discarded=removed,lowColor=int(low.sum()),center=ctr.tolist(),axes=axes.tolist(),scale=scale,export_reference_mm=dmm,time_s=time.time()-start,blender=bpy.app.version_string)
 (W/'report.json').write_text(json.dumps(data,indent=2),'utf8')
try:build()
except BaseException:
 (W/'error.txt').write_text(traceback.format_exc()[:3500],'utf8');raise
