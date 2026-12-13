"""One factor at a time. All products local to this diagnostic. No changes to previous assets or acceptance logic."""
import sys,importlib.util,concurrent.futures as cf,shutil
from pathlib import Path
base=Path(__file__).resolve().parents[1]
source=base.parent/'大件实测11'
sys.path.insert(0,str(source/'src'))
from geometry import *
import dispatch as dp
old=source/'src'
wtext=(old/'guard/produce.py').read_text('utf8')
# N = W without the final mesh smoothing, D = W without carving, X = W with 1.5x sampling, G = S field on W's grid, M = S without final smoothing.
def code(v):
 text=wtext if v!='M' else (old/'direct/produce.py').read_text('utf8')
 if v in ['M','N']:text=text.replace('for f in [.52,-.48]*4+[.45,.45]:','for f in []:')
 if v=='D':text=text.replace("depth=ev.get('depth')","depth=None")
 if v=='X':text=text.replace('else 289','else 433')
 if v=='G':
  a=text.index('def carve(');b=text.index(' for ax in range(3):',a)
  text=text[:a]+"""def carve(ev,P,scale):
 vec=np.linspace(-.825,.825,289,dtype='f')
 s=ev['grid'].astype('f')/30000
"""+text[b:]
  text=text.replace("('depth' in ev)==(o['arm'] in 'W')","'grid' in ev and o['arm']=='W'")
 assert text!=wtext
 dest=base/'src'/v;dest.mkdir(exist_ok=True)
 p=dest/'produce.py';b=text.encode()
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
def generate_grid(k):
 # Re-express the original signed Poisson field in the coordinate frame, samples and spacing used for W.
 d=base/'evidence'/k;d.mkdir(exist_ok=True,parents=True);p=d/'W.npz'
 if p.with_suffix('.json').exists():return
 f=r/'evidence'/k/'S.npz';ev=np.load(f);w=np.load(r/'evidence'/k/'W.npz')
 assert read(r/'direct'/(k+'-S')/'build-seal.json')['input']['evidence.npz']==sha(f)
 for key in ('rgb','K','R','t','center','size','frames'):assert np.array_equal(ev[key],w[key])
 assert np.array_equal(ev['sd']>0,w['sd']>0) and np.max(np.abs(ev['sd']-w['sd']))<1e-6
 a=read(r/'center'/(k+'-W')/'report.json')
 oldgrid=ev['sdf'];vec=np.linspace(-.825,.825,289,dtype='f')*a['scale']
 mat=ev['pose']/float(ev['step_mm']);tr=(ev['trans']-ev['offset'])/float(ev['step_mm'])
 yy,zz=np.meshgrid(vec,vec,indexing='ij');points=np.stack([yy,zz],axis=2)@mat[1:]+tr
 aligned=np.empty((289,289,289),'int16')
 for i,x in enumerate(vec):
  pos=points+mat[0]*x
  aligned[i]=ndimage.map_coordinates(oldgrid,np.moveaxis(pos,-1,0),order=1,cval=-30000)
 np.savez(p,**{key:w[key] for key in ('rgb','K','sd','R','t','center','size','frames')},grid=aligned)
 p.with_suffix('.json').write_text(json.dumps(dict(hash=sha(p),original=sha(f),shape=aligned.shape,spacing_mm=a['scale']*1.65/288)))
def job(v,k):
 a='S' if v=='M' else 'W'
 key=k+'-'+a
 oldk=r/('direct' if a=='S' else 'center')/key
 record=read(oldk/'build-seal.json')
 assert record['input']['produce.py']==sha(old/('direct' if a=='S' else 'guard')/'produce.py')
 assert record['input']['evidence.npz']==sha(r/'evidence'/k/(a+'.npz'))
 ext=old/('direct/dispatch.py' if a=='S' else 'dispatch.py')
 spec=importlib.util.spec_from_file_location('dispatcher_'+v+k,ext)
 work=importlib.util.module_from_spec(spec);spec.loader.exec_module(work)
 if v=='G':generate_grid(k);work.root=base
 work.here=base/'src'/v;dest=base/'jobs'/v;d=dest/key
 if not (d/'build-seal.json').exists():work.call(key,'build',dest)
 assert read(d/'build-seal.json')['input']['produce.py']==sha(work.here/'produce.py')
 if v!='G':assert record['input']['evidence.npz']==read(d/'build-seal.json')['input']['evidence.npz']
 a0=read(d/'report.json');a1=read(oldk/'report.json')
 for q in ['center','axes','export_reference_mm','scale']:assert np.allclose(a0[q],a1[q])
 if v in ('N','M'):assert a0['vertices']==a1['vertices'] and a0['faces']==a1['faces']
 if not (d/'verify-seal.json').exists():
  shutil.copyfile(oldk/'cameras.json',d/'cameras.json')
  work.here=old;work.call(key,'verify',dest)
 assert sha(oldk/'cameras.json')==sha(d/'cameras.json')
 print('DONE',k,v,a0['vertices'],flush=True)
if __name__=='__main__':
 dp.check()
 for v in sys.argv[1] if len(sys.argv)>1 else 'NGDXM':
  code(v)
  with cf.ThreadPoolExecutor(1 if v=='X' else 2) as pool:
   futures=[pool.submit(job,v,k) for k in lf]
   for task in futures:
    try:task.result()
    except Exception as exc:print('ERROR',v,exc,flush=True);import traceback;traceback.print_exc()
 dp.check()
