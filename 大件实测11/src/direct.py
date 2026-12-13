"""A separate post-hoc route. This route consumes the other scanner, never score it against that scanner."""
from scan import *
from scipy import fft
import dispatch as dp, shutil, time, types
tool=r/'src/direct';tool.mkdir(exist_ok=True)
def prepare_cloud(k):
 q=r/'evidence'/k/'S.npz'
 if q.with_suffix('.json').exists():return
 xyz,n=plane(k,True);ok=xyz[:,2]>1.2;xyz=xyz[ok];n=n[ok]
 n[:,0]*=-1;xyz[:,0]*=-1
 # Trilinear scatter at 0.30 mm followed by a discrete Poisson solve for the indicator.
 h=.30;low=xyz.min(0)-h*13.;points=(xyz-low)/h
 size=tuple(fft.next_fast_len(int(m)+15,real=True) for m in points.max(0))
 print('points',k,len(xyz),size,flush=True)
 p=points.astype('i');f=points-p
 ij=np.empty((8,len(points)),'i');weights=np.empty_like(ij,dtype='f')
 for a,off in enumerate(itertools.product(range(2),repeat=3)):
  ij[a]=np.ravel_multi_index((p+off).T,size);weights[a]=np.prod(np.where(off,f,1-f),1)
 density=np.zeros(size,'f');np.add.at(density.ravel(),ij,weights)
 # Normalise for patch-dependent sampling density, integrating a ~1.2-cell neighbourhood.
 rho=ndimage.map_coordinates(ndimage.gaussian_filter(density,1.2),points.T,order=1)
 amp=1/np.maximum(rho,np.median(rho)*.48)
 div=np.zeros(size,'f')
 for i in range(3):
  density.fill(0);np.add.at(density.ravel(),ij,weights*(n[:,i]*amp))
  div+=(np.roll(density,-1,axis=i)-np.roll(density,1,axis=i))*.5
 del density
 arr=fft.rfftn(div,workers=3);del div
 freqs=[(4*np.sin(np.pi*(fft.rfftfreq if i==2 else fft.fftfreq)(v))**2).astype('f') for i,v in enumerate(size)]
 denom=freqs[0][:,None,None]+freqs[1][None,:,None]+freqs[2][None,None,:];denom[0,0,0]=1
 arr/=denom;arr[0,0,0]=0;del denom
 field=fft.irfftn(arr,s=size,workers=3);del arr
 ndimage.gaussian_filter(field,.78,output=field)
 level=np.median(ndimage.map_coordinates(field,points.T,order=1))
 field-=level
 print('field',k,level,np.percentile(field.ravel()[::51],[0,20,80,100]),flush=True)
 # Clip the unmeasured underside at the floor exclusion boundary. No supplied triangle mesh.
 field[:,:,:13]=np.minimum(field[:,:,:13],-.07)
 for i in range(3):
  for b in [0,-1]:assert field.take(b,axis=i).max()<0,'open boundaries'
 d=read(out/(k+'-axischeck.json'))['scores']['W']
 src=r/'evidence'/k/'R.npz'
 assert sha(src)==read(r/'run1'/(k+'-R')/'build-seal.json')['input']['evidence.npz']
 with np.load(src) as inp:
  np.savez(q,**dict(inp),sdf=np.rint(np.clip(field,-1,1)*30000).astype('int16'),step_mm=h,offset=low,pose=d['rot'],trans=d['t'])
 q.with_suffix('.json').write_text(json.dumps(dict(hash=sha(q),cloud_sha=sha(s/'revopoint'/k/'fuse.ply'),rgb_sha=sha(src),registration='W. fixed x flip before ICP',count=len(n),step=h,level=float(level),depth_pct=None),indent=1))
def make_code():
 original=(r/'src/produce.py').read_text()
 code=original[:original.index('def carve')]+original[original.index('def extract'):]
 code=code.replace('n=len(vec);size=(n-1,)*3','size=tuple(v-1 for v in s.shape)')
 handle=original[original.index(' # Resolve ambiguous'):original.index(' return s,vec')]
 code=code.replace(' s,vec=carve(ev,P,scale)',""" s=ev['sdf'].astype('f')/30000
 vec=np.array([0.,1.],'f')
"""+handle.rstrip())
 code=code.replace("v,f=extract(s,vec)","v,f=extract(s,vec)\n v=((v*float(ev['step_mm'])+ev['offset']-ev['trans'])@ev['pose'].T/scale).astype('f')\n del s").replace("in 'BCRTL'","in 'S'")
 (tool/'produce.py').write_bytes(code.encode())
 code=(r/'src/dispatch.py').read_text().replace("and a in 'AKBCRTLPHJWOV'","and a=='S'").replace("here=Path(__file__).resolve().parent;root=here.parent;","here=Path(__file__).resolve().parent;root=here.parents[1];")
 (tool/'dispatch.py').write_bytes(code.encode())
 mod=types.ModuleType('direct_dispatch');mod.__file__=str(tool/'dispatch.py')
 exec(compile(code,mod.__file__,'exec'),mod.__dict__)
 return mod
if __name__=='__main__':
 dp.check();direct=make_code()
 for k in lf:
  key=k+'-S';p=r/'direct'/key
  prepare_cloud(k)
  if not (p/'build-seal.json').exists():direct.call(key,'build','direct')
  d=read(r/'center'/(k+'-W')/'cameras.json');d['id']=key
  if not (p/'verify-seal.json').exists():
   (p/'cameras.json').write_text(json.dumps(d,indent=1))
   direct.here=dp.here;direct.call(key,'verify','direct');direct.here=tool
  for name,ext in [('models','glb'),('blend','blend')]:
   f=r/'交付'/name/(key+'.'+ext);shutil.copyfile(p/('model.'+ext),f)
   assert read(p/'build-seal.json')['outputs']['model.'+ext]==sha(f)
