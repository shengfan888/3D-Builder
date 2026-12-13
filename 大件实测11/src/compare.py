from scan import *
from contextlib import redirect_stdout
import io
def mesh(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);primitive=g['meshes'][0]['primitives'][0]
 def get(j):
  a=g['accessors'][j];v=g['bufferViews'][a['bufferView']];dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
  return np.frombuffer(b,dtype,a['count']*(3 if a['type']=='VEC3' else 1),28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,3))
 v=get(primitive['attributes']['POSITION']).astype('d');f=get(primitive['indices']).astype('i')
 return v[:,[0,2,1]]*[1.,-1.,1.],f
def area_sample(vertices,faces,n,seed):
 rng=np.random.default_rng(seed);i,j,k=vertices[faces].transpose(1,0,2)
 area=np.linalg.norm(np.cross(j-i,k-i),axis=1);p=rng.choice(len(area),n,p=area/area.sum())
 a,b=rng.random((2,n,1));a=np.sqrt(a)
 return (1-a)*i[p]+(a*(1-b))*j[p]+a*b*k[p]
def glob(X,Y):
 x=X-X.mean(0);y=Y-Y.mean(0);u,s,vt=np.linalg.svd(x.T@y)
 if np.linalg.det(u@vt)<0:u[:,-1]*=-1
 Q=u@vt;return Q,Y.mean(0)-X.mean(0)@Q
def icp(x,y,tree,R,t,n,both=True):
 orig=cKDTree(x) if both else None
 for i in range(n):
  d,ids=tree.query(x@R+t)
  S=d<np.percentile(d,90)
  a=x[S];b=y[ids[S]]
  if both:
   d2,ids2=orig.query((y-t)@R.T)
   S2=d2<np.percentile(d2,92)
   a=np.vstack((a,x[ids2[S2]]));b=np.vstack((b,y[S2]))
  rot,tr=glob(a,b)
  step=np.linalg.norm(tr-t)+50*np.linalg.norm(rot-R)
  R,t=rot,tr
  if step<.0008:break
 return R,t
def test(k,surface,fit,sc,a):
 key=k+'-'+a;p=r/'run1'/key
 vertices,f=mesh(p/'model.glb')
 vertices*=read((p if a!='W' else r/'center'/key)/'cameras.json')['mm_per_asset_m']
 X=area_sample(vertices,f,1500,726);Y=fit[:3800];tree=cKDTree(Y)
 if sc is None:
  trials=[]
  for yaw in np.arange(0,360,20):
   R=Rotation.from_euler('z',yaw,degrees=True).as_matrix()
   t=Y.mean(0)-X.mean(0)@R
   R,t=icp(X,Y,tree,R,t,12,False)
   trials.append((tree.query(X@R+t)[0].clip(0,7).mean(),R,t))
  viable=sorted(trials,key=lambda a:a[0])[:3]
 else:
  R,t=sc;viable=[(0,R,Y.mean(0)-X.mean(0)@R),(0,R,t)]
 fine=[]
 for _,R,t in viable:
  R,t=icp(X,Y,tree,R,t,18)
  fine.append((tree.query(X@R+t)[0].clip(0,7).mean(),R,t))
 _,R,t=min(fine,key=lambda a:a[0])
 X=area_sample(vertices,f,9600,744);Y=fit[:11000]
 R,t=icp(X,Y,cKDTree(Y),R,t,24)
 x=area_sample(vertices,f,75000,515)@R+t;y=surface
 dx=cKDTree(y).query(x)[0];dy=cKDTree(x).query(y)[0]
 h=lambda q:float(np.mean(q))
 d=dict(geometry_mean=(h(dx)+h(dy))/2,partial_scan_to_model=h(dy),partial_model_to_scan=h(dx),p90=(float(np.percentile(dx,90))+float(np.percentile(dy,90)))/2)
 for b in [1,2,3]:
  precision,recall=h(dx<=b),h(dy<=b)
  d['f'+str(b)]=100*2*precision*recall/max(precision+recall,1e-8)
  if b==2:d['recall2']=recall*100;d['precision2']=precision*100
 top=surface[:,2]>np.quantile(surface[:,2],.85);d['highest15pct_mean']=h(dy[top])
 d['volume_cm3']=float(abs(np.einsum('ij,ij->',vertices[f[:,0]],np.cross(vertices[f[:,1]],vertices[f[:,2]])))/6000)
 d.update(rot=R.tolist(),t=t.tolist(),extent=(x.max(0)-x.min(0)).tolist(),model_height=float(np.ptp(x[:,2])),fit=len(fit),test=len(y))
 print(key,*(round(d[q],3) for q in ['geometry_mean','p90','f2','highest15pct_mean','model_height','volume_cm3']),flush=True)
 return d,(R,t)
def compute(k,sets,reverse=False):
 with redirect_stdout(io.StringIO()):p=plane(k)
 if reverse:p[:,0]*=-1.
 pts=p[p[:,2]>1.2];np.random.default_rng(1107).shuffle(pts,axis=0)
 fit=pts[:len(pts)//2];hold=pts[len(pts)//2:]
 dest=out/(k+('-axischeck.json' if reverse else '-scan.json'))
 res=read(dest) if dest.exists() else dict(scanner_count=len(p),height=float(p[:,2].max()),scan_size=np.ptp(pts,axis=0).tolist(),scores={})
 seed=None
 for a in sets:
  if a in res['scores']:
   if a=='R':seed=np.array(res['scores'][a]['rot']),np.array(res['scores'][a]['t'])
   continue
  d,tr=test(k,hold,fit,seed,a);res['scores'][a]=d
  if a=='R':seed=tr
  dest.write_text(json.dumps(res,indent=1))
if __name__=='__main__':
 for k in lf:compute(k,sys.argv[1] if len(sys.argv)>1 else 'RAKBCTL')
