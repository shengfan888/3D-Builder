"""Follow-up isolated job. Same read-only input as T / P / J. Protect geometry near many silhouettes."""
from cameras import *
import dispatch as dp,concurrent.futures as cf
from compare import compute
from bonus import frames
def job(k):
 key=k+'-W';q=r/'evidence'/k
 for ext in ['.npz','.json']:
  if not (q/('W'+ext)).exists():shutil.copyfile(q/('T'+ext),q/('W'+ext))
 if not (r/'run1'/key/'build-seal.json').exists():dp.call(key,'build','run1')
 assert read(r/'run1'/key/'build-seal.json')['input']['evidence.npz']==read(r/'run1'/(k+'-J')/'build-seal.json')['input']['evidence.npz']
def camera(k,a,more):
 version='bonus' if more else 'center';key=k+'-'+a;p=r/version/key
 if (p/'verify-seal.json').exists():return
 p.mkdir(exist_ok=True,parents=True)
 src=r/'run1'/key
 for f in ['model.glb','report.json','build-seal.json']:
  if not (p/f).exists():shutil.copyfile(src/f,p/f)
 main=read(r/'center'/(k+'-'+('J' if a=='W' else a))/'cameras.json')
 main['id']=key
 if a=='W':
  assert np.allclose(read(src/'report.json')['axes'],read(r/'run1'/(k+'-J')/'report.json')['axes'])
 if more:
  meta=read(src/'report.json');angles=rig(k,'R',frames);ref=read(r/'run1'/(k+'-R')/'report.json')
  main['cameras']=[dict(frame=n,K=K.ravel().tolist(),dist=D.tolist(),R=(P@main['transform']['Q']@meta['axes']).tolist(),t=(P@ref['center']+t).tolist()) for n,P,t in zip(frames,angles[0],angles[1])]
 (p/'cameras.json').write_text(json.dumps(main,indent=1))
 dp.call(key,'verify',version)
if __name__=='__main__':
 dp.check();base=dp.here;fine=base/'guard';fine.mkdir(exist_ok=True)
 code=(base/'fine/produce.py').read_text().replace("in 'PJ'","in 'W'").replace("in 'PHJ'","in 'W'").replace("sd-.36","sd+.32").replace("m.partition((1,2),axis=1)","m.partition((1,2,7),axis=1)").replace("hull=np.minimum(hull,(q[:,2]+3.45/scale)*.78)","hull=np.minimum(hull,np.maximum((q[:,2]+3.45/scale)*.78,2.7/scale-m[:,7]))")
 assert '2.7/scale' in code and 'sd+.32' in code
 (fine/'produce.py').write_bytes(code.encode('utf8'))
 dp.here=fine
 with cf.ThreadPoolExecutor(2) as pool:list(pool.map(job,lf))
 dp.here=base
 with cf.ThreadPoolExecutor(2) as pool:
  jobs=[pool.submit(camera,k,a,more) for more,arms in [(False,'W'),(True,'CHJW')] for a in arms for k in lf]
  for task in jobs:task.result()
 for k in lf:compute(k,'RW')
