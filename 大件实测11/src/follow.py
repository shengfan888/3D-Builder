"""Frozen diagnostic follow-up. P=T+2mm clearance. H=R with denser grid. J=P with denser grid."""
from cameras import *
import dispatch as dp,concurrent.futures as cf
from compare import compute
def branch(k,a):
 tag=k+'-'+a;input='R' if a=='H' else 'T'
 dest=r/'evidence'/k
 for ext in ['.npz','.json']:
  to=dest/(a+ext)
  if not to.exists():shutil.copyfile(dest/(input+ext),to)
 if not (r/'run1'/tag/'build-seal.json').exists():dp.call(tag,'build','run1')
 assert read(r/'run1'/tag/'build-seal.json')['input']['evidence.npz']==read(r/'run1'/(k+'-'+input)/'build-seal.json')['input']['evidence.npz']
 setup(k,a,False);setup(k,a,True)
def verify(p):
 k,a,ver=p;tag=k+'-'+a
 if not (r/ver/tag/'verify-seal.json').exists():dp.call(tag,'verify',ver)
if __name__=='__main__':
 dp.check();base=dp.here;path=base/'fine';path.mkdir(exist_ok=True)
 code=(base/'produce.py').read_text()
 code=code.replace("in 'CT'","in 'PJ'").replace("in 'BCRTL'","in 'PHJ'").replace("1.45/scale","3.45/scale").replace("N=193 if ev['size'].max()>250 else 145","N=grid").replace("ctr,axes,scale,P,cams=rig(ev)","global grid\n grid=193 if o['arm']=='P' else 289\n ctr,axes,scale,P,cams=rig(ev)")
 (path/'produce.py').write_bytes(code.encode('utf8'))
 jobs=[(k,a) for a in 'PHJ' for k in lf]
 dp.here=path
 with cf.ThreadPoolExecutor(2) as pool:
  fut=[pool.submit(branch,k,a) for k,a in jobs]
  for t in fut:t.result()
 dp.here=base
 with cf.ThreadPoolExecutor(2) as pool:
  list(pool.map(verify,[(k,a,ver) for ver in ['run1','alt'] for k,a in jobs]))
 for k in lf:compute(k,'RPHJ')
