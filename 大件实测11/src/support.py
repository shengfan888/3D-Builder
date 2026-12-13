from cameras import *
import dispatch as dp
dp.check()
src=r/'src';floor=src/'floor';floor.mkdir(exist_ok=True);q=r/'evidence/drill'
for ext in ['.json','.npz']:
 if not (q/('V'+ext)).exists():shutil.copyfile(q/('O'+ext),q/('V'+ext))
# Derive a support plane only from measured depths outside the RGB masks. X,Y,Z are local object coordinates.
code=(src/'visible/produce.py').read_text().replace("in 'BCRTLO'","in 'BCRTLOV'")
code=code.replace('s,vec=carve(ev,P,scale)',"""global normal_floor,intercept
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
 s,vec=carve(ev,P,scale)""")
code=code.replace('  return hull','  floor=(normal_floor[0]*x+normal_floor[1]*y+z)-(intercept/scale)\n  return np.minimum(hull,floor)')
(floor/'produce.py').write_bytes(code.encode('utf8'))
dp.here=floor
if not (r/'run1/drill-V/build-seal.json').exists():dp.call('drill-V','build','run1')
dp.here=src;p=r/'center/drill-V';p.mkdir(exist_ok=True,parents=True)
for name in ['model.glb','report.json','build-seal.json']:
 if not (p/name).exists():shutil.copyfile(r/'run1/drill-V'/name,p/name)
cam=read(r/'center/drill-B/cameras.json');cam['id']='drill-V'
assert np.allclose(read(p/'report.json')['center'],read(r/'run1/drill-B/report.json')['center'])
(p/'cameras.json').write_text(json.dumps(cam,indent=1))
if not (p/'verify-seal.json').exists():dp.call('drill-V','verify','center')
