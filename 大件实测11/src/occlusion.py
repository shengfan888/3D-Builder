"""Drill O. Keep B's geometry algorithm, but do not treat an observed, closer occluder as an empty silhouette ray."""
from cameras import *
from evidence import readrgb
import dispatch as dp
src=r/'src';folder=src/'visible';folder.mkdir(exist_ok=True);k='drill'
dp.check()
q=r/'evidence/drill'
if not (r/'run1/drill-O/build-seal.json').exists():
 with np.load(q/'B.npz') as b:ev=dict(b)
 raw=[]
 for ix,j in enumerate(ev['frames']):
  mask=ev['sd'][ix]>0
  depth=load(lm/'depth'/f'{j:06}.png')
  K0=np.array(read(lm/'scene_camera.json')[str(j)]['cam_K']).reshape(3,3)
  u,v=np.rint(K0[:2,2]-ev['K'][ix,:2,2]).astype('i')
  obs=np.zeros((408,408),'f');y,x=np.mgrid[:408,:408];x+=u;y+=v
  m=(x>=0)&(x<640)&(y>=0)&(y<480)&(~mask)
  obs[m]=depth[y[m],x[m]];obs=cv.medianBlur(obs,3);obs[mask]=0
  raw.append(obs)
 ev['occluder']=np.array(raw);np.savez(q/'O.npz',**ev)
 desc=read(q/'B.json');desc.update(arm='O',hash=sha(q/'O.npz'),occlusion_only=True);(q/'O.json').write_text(json.dumps(desc,indent=1))
 code=(src/'produce.py').read_text().replace("in 'BCRTL'","in 'BCRTLO'").replace('m[:,j]=(sd-.36)*d/focal[j]',"""m[:,j]=(sd-.36)*d/focal[j]
   visible=ev['occluder'][j,(v+.5).astype('i'),(u+.5).astype('i')]
   m[:,j]=np.where((sd<0)&(sd>-30)&(visible>0)&(d*scale>visible+12.),3.,m[:,j])""")
 (folder/'produce.py').write_bytes(code.encode('utf8'))
 dp.here=folder;dp.call('drill-O','build','run1')
dp.here=src
for ver in ['run1','center']:
 p=r/ver/'drill-O';p.mkdir(exist_ok=True,parents=True)
 if (p/'verify-seal.json').exists():continue
 for f in ['model.glb','report.json','build-seal.json']:
  if not (p/f).exists():shutil.copyfile(r/'run1/drill-O'/f,p/f)
 cam=read(r/ver/'drill-B/cameras.json');cam['id']='drill-O'
 assert np.allclose(read(p/'report.json')['center'],read(r/'run1/drill-B/report.json')['center'])
 (p/'cameras.json').write_text(json.dumps(cam,indent=1));dp.call('drill-O','verify',ver)
