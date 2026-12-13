"""Post-hoc positive control. No synthetic depth contributes to the original comparison."""
from ablation import *
import subprocess
folder=base/'probe';folder.mkdir(exist_ok=True)
def material(k):
 out=folder/'evidence'/k;out.mkdir(exist_ok=True,parents=True)
 if (out/'W.json').exists():return
 ss=r/'direct'/(k+'-S');md=read(ss/'report.json')
 assert sha(ss/'model.glb')==read(ss/'build-seal.json')['outputs']['model.glb']
 with np.load(r/'evidence'/k/'W.npz') as f:ev=dict(f)
 assert sha(r/'evidence'/k/'W.npz')==read(r/'run1'/(k+'-W')/'build-seal.json')['input']['evidence.npz']
 assert list(ev['frames'])==cfg[k]['fit'] and not set(cfg[k]['hold'])&set(cfg[k]['fit'])
 fit=[dict(K=K.ravel().tolist(),R=(R@md['axes']).tolist(),t=(R@md['center']+T).tolist()) for K,R,T in zip(ev['K'],ev['R'],ev['t'])]
 desc=out/'cameras.json';desc.write_text(json.dumps(dict(k=k,cameras=dict(fit=fit,check=read(ss/'cameras.json')['cameras']))))
 subprocess.run(['node',str(base/'src/depth.mjs'),str(desc)],check=True)
 def retrieve(mode):
  p=Path(str(desc)+'.'+mode);z=np.fromfile(p,'<f');return z
 z=retrieve('check').reshape(6,480,640)
 with np.load(ss/'observed.npz') as ref:true=ref['depth']
 common=(z>0)&(true>0)
 overlap=common.sum()/((z>0)|(true>0)).sum();err=np.mean(abs(z-true)[common])
 print('Projection check',k,overlap,err,flush=True)
 assert overlap>.998 and err<.025
 ev['depth']=retrieve('fit').reshape(32,408,408)
 np.savez(out/'W.npz',**ev)
 p=dict(hash=sha(out/'W.npz'),source='S rendered on 32 training cameras, positive control only',S=sha(ss/'model.glb'),check_iou=float(overlap),check_mae_mm=float(err))
 (out/'W.json').write_text(json.dumps(p,indent=1))
def probe(k,v):
 d=base/'src'/v;d.mkdir(exist_ok=True)
 script=wtext if v=='P' else wtext.replace('3.45/scale','.50/scale')
 if v in 'FL':
  script=script.replace('np.maximum((q[:,2]+.50/scale)*.78,2.7/scale-m[:,7])','(q[:,2]+.50/scale)*.78')
  assert '2.7/scale-m[:,7]' not in script
 assert (v=='P')==(script==wtext)
 script_path=d/'produce.py'
 if script_path.exists():assert script_path.read_text('utf8')==script
 else:script_path.write_bytes(script.encode())
 spec=importlib.util.spec_from_file_location('probe_'+v+k,old/'dispatch.py')
 work=importlib.util.module_from_spec(spec);spec.loader.exec_module(work)
 if v in 'PTF':work.root=folder
 work.here=d;dest=base/'jobs'/v;key=k+'-W';p=dest/key
 if not (p/'build-seal.json').exists():work.call(key,'build',dest)
 b=read(p/'build-seal.json')
 assert b['input']['evidence.npz']==sha(work.root/'evidence'/k/'W.npz') and b['input']['produce.py']==sha(script_path)
 if not (p/'verify-seal.json').exists():
  shutil.copyfile(r/'center'/key/'cameras.json',p/'cameras.json');work.here=old
  work.call(key,'verify',dest)
 print('OK',v,k,flush=True)
if __name__=='__main__':
 dp.check()
 for k in lf:material(k)
 for v in sys.argv[1] if len(sys.argv)>1 else 'PTUFL':
  with cf.ThreadPoolExecutor(2) as pool:
   futures=[pool.submit(probe,k,v) for k in lf]
   for task in futures:task.result()
 dp.check()
