"""Build isolated job adapters from the recorded previous task scripts. No changes to production06 or the prior run."""
from pathlib import Path
p=Path(__file__).resolve().parent;base=p.parents[1]/'手办实测10/src'
def adapt(name,patch):
 text=(base/name).read_text('utf8')
 for a,b in patch:
  assert a in text,a
  text=text.replace(a,b)
 (p/name).write_bytes(text.encode('utf8'))
if (p/'produce.py').exists():
 raise SystemExit('Historical bootstrap only. The delivered scripts include later revisions. Use the existing workers.')
adapt('dispatch.py',[("['ape','cat','duck'] and a in 'AKBC'","['lucy','dragon','drill'] and a in 'AKBCRTLPHJWOV'"),('lm10-', 'detail11-')])
adapt('produce.py',[('190.99','406.99'),('(192,192)','(408,408)'),("o['arm']=='C'","o['arm'] in 'CT'"),("o['arm'] in ['B','C']","o['arm'] in 'BCRTL'"),("N=145","N=193 if ev['size'].max()>250 else 145"),('c[low]=np.median','c[low]=np.median')])
adapt('verify.py',[('rays=np.c_[x,y,np.ones(len(y))]@np.linalg.inv(K).T@R',"""rays=np.c_[x,y,np.ones(len(y))]@np.linalg.inv(K).T
  if 'dist' in cam:
   k1,k2,_,_,k3=cam['dist'];original=rays[:,:2].copy()
   for _ in range(7):
    rad=(rays[:,:2]**2).sum(1)
    rays[:,:2]=original/(1+rad*(k1+rad*(k2+rad*k3)))[:,None]
  rays=rays@R"""),('lo=np.maximum(0,np.floor(uv.min(0)).astype(int)-1)','lo=np.maximum(0,np.floor(uv.min(0)).astype(int)-15)'),('np.ceil(uv.max(0)).astype(int)+2','np.ceil(uv.max(0)).astype(int)+16'),('if order[\'id\'][-1] in \'AK\' else d','if order.get("double_check") else d')])
