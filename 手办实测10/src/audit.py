"""Consistency and sensitivity checks. No dependency on official 3D meshes."""
from pathlib import Path
import struct,hashlib,json,numpy as np
from score import root,out,sha,read,load,cv,avg
def metrics(path,scale):
 b=path.read_bytes()
 n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);p=g['meshes'][0]['primitives'][0]
 def get(j):
  a=g['accessors'][j];v=g['bufferViews'][a['bufferView']]
  dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
  return np.frombuffer(b,dtype,a['count']*(3 if a['type']=='VEC3' else 1),28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,3))
 v=get(p['attributes']['POSITION']).astype('d')*scale;f=get(p['indices']).astype('i')
 i,j,k=v[f].transpose((1,0,2));vol=abs((np.cross(i,j)*k).sum())/6000
 edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
 edge=np.sort(edges,1);unique,count=np.unique(edge,axis=0,return_counts=True)
 assert count.max()==count.min()==2
 assert np.all(np.sort(edges[:,0]*len(v)+edges[:,1])==np.sort(edges[:,1]*len(v)+edges[:,0]))
 return dict(approx_mesh_volume_cm3=vol,edges=len(unique),euler_characteristic=len(v)-len(unique)+len(f),vertices=len(v))
def cams(z):return -np.einsum('nji,nj->ni',z['R'],z['t'])
def old(k,ref):
 a=np.load(root/'r1/inputs'/k/'A.npz');X,Y=cams(a),cams(ref);x=X-X.mean(0);y=Y-Y.mean(0)
 u,s,vt=np.linalg.svd(y.T@x);S=np.diag([1.,1.,np.linalg.det(u@vt)]);Q=u@S@vt
 scale=np.trace(S@np.diag(s))/np.sum(x*x)
 r=read(root/'fit'/k/'colmap/solution.json')['models'][0]
 return dict(photo_count=r['n'],mean_colmap_reproj_px=r['error'],median_camera_center_difference_mm=float(np.median(np.linalg.norm(x@Q.T*scale-y,axis=1))),faces=read(root/'r1'/(k+'-A')/'report.json')['faces'])
def check(it):
 k=it['k'];path=root/'source/test'/f"{it['id']:06}"
 inputs={a:dict(np.load(root/'evidence'/k/(a+'.npz'))) for a in 'AKBC'}
 for a,x in inputs.items():
  assert ('depth' in x)==(a=='C')
  for q in 'rgb center size frames'.split():assert np.array_equal(x[q],inputs['A'][q])
  assert np.array_equal(x['sd']>0,inputs['A']['sd']>0)
  if a in 'KBC':assert np.array_equal(x['K'],inputs['B']['K'])
 for q,v in inputs['B'].items():
  if q!='sd':assert np.array_equal(v,inputs['C'][q])
 spread=float(np.max(np.ptp(np.array([x['sd'] for x in inputs.values()]),axis=0)))
 assert spread<1e-6
 stats={a:metrics(out/'models'/(k+'-'+a+'.glb'),it['info'][a]['factor'] if a!='D' else 1000) for a in 'AKBCD'}
 center={a:[] for a in 'AKBC'};data={a:dict(np.load(root/'r2'/(k+'-'+a)/'observed.npz')) for a in center}
 for j,f in enumerate(it['shots']):
  id=f['id'];d=load(path/f'depth/{id:06}.png').astype('f');m=load(path/f'mask_visib/{id:06}_000000.png')>0
  z=read(path/'scene_gt.json')[str(id)][0]['cam_t_m2c'][2]
  valid=cv.erode(m.astype('uint8'),None).astype(bool)&(cv.erode(d,None)>0)&(cv.dilate(d,None)-cv.erode(d,None)<26)&(np.abs(d-z)<120)
  for a in center:valid&=(data[a]['depth'][j]>0)&(data[a]['centered'][j]>0)
  for a in center:
   center[a].append([avg(abs(data[a][q][j]-d)[valid]) for q in ['depth','centered']])
 center={a:np.mean(center[a],0).tolist() for a in center}
 return dict(key=k,models=stats,rgb_and_binary_masks_identical=True,max_distance_field_spread_px=spread,pose_baseline=old(k,inputs['B']),camera_corners={a:read(root/'fit'/k/('board-'+a+'.json'))['median'] for a in 'AK'},same_support_before_and_centered=center)
if __name__=='__main__':
 main=read(out/'data/results.json');extra=read(out/'data/extra.json')
 res=[check(it) for it in main['items']]
 for r in res:print(r['key'],[round(t['approx_mesh_volume_cm3'],2) for t in r['models'].values()],[t['euler_characteristic'] for t in r['models'].values()],r['pose_baseline'],r['camera_corners'],np.round(list(r['same_support_before_and_centered'].values()),3).tolist())
 print('centered',np.mean([list(r['same_support_before_and_centered'].values()) for r in res],axis=0))
 for prefix,test in [('primary',main),('extra',extra)]:
  f=[x for it in test['items'] for x in it['shots']]
  print(prefix,[(key,sum(a[key] for a in f)) for key in ['gt','valid','common']])
  for it in test['items']:
   for name,h in it['files'].items():assert sha(out/name)==h
   for s in it['shots']:assert sha(root/'source/test'/f"{it['id']:06}/rgb/{s['id']:06}.png")==sha(out/'rgb'/(s['tag']+'.png'))
 print('all raw photos, test inputs, topology ok')
 (out/'data/audit.json').write_text(json.dumps(res,indent=1))
