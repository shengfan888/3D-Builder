from measure import *
guard='guard' in sys.argv
arms='WUPTGS' if not guard else 'WUTSFGL'
label='薄边开关' if guard else '深度回放'
def top(x):
 n=int(.15*len(x));y=np.zeros(len(x),bool);y[np.argpartition(x,-n)[-n:]]=True;return y
def run():
 rows=[];summary={}
 for k in lf:
  obs={a:observe(k,a) for a in arms}
  for a,it in obs.items():
   for ca,cw in zip(it.cam['cameras'],obs['W'].cam['cameras']):
    for name in ['R','t','K','frame','dist']:assert np.allclose(ca[name],cw[name])
  if guard:
   assert obs['F'].input==obs['T'].input and obs['L'].input==obs['U'].input
   assert sha(base/'src/F/produce.py')==sha(base/'src/L/produce.py')
  else:assert obs['P'].input==obs['T'].input and obs['U'].input==obs['W'].input
  assert sha(base/'src/P/produce.py')==sha(old/'guard/produce.py')
  assert sha(base/'src/T/produce.py')==sha(base/'src/U/produce.py')
  for j,fr in enumerate(cfg[k]['hold']):
   _,rgb,m,d,valid=record(k,fr)
   common=np.logical_and.reduce([m]+[t.z[j]>0 for t in obs.values()])
   inside=sd(common)>6
   assert inside.sum()>1200
   target=field(rgb.astype('f'))[inside];basefield=field(obs['S'].n[j])[inside]
   for a,it in obs.items():
    u=field(it.n[j])[inside]
    p=it.z[j]>0
    base_error=abs(it.z[j]-obs['S'].z[j])[inside]
    row=dict(subject=k,frame=fr,arm=a,interior=int(inside.sum()),iou=100*mean(p&m)/mean(p|m),hit5=100*mean((p&(abs(it.z[j]-d)<=5))[valid]),spearman_rgb=float(spearmanr(u,target).statistic),overlap_rgb=100*mean(top(target)[top(u)]),z_mae_to_S=mean(base_error),rho_to_S=float(spearmanr(u,basefield).statistic),overlap_to_S=100*mean(top(basefield)[top(u)]))
    rows.append(row)
  summary[k]={}
  for a,it in obs.items():
   z=[x for x in rows if x['subject']==k and x['arm']==a]
   stat={q:mean([v[q] for v in z]) for q in list(z[0])[3:]}
   print(k,a,*[round(stat[q],3) for q in stat])
   stat.update(faces=it.meta['faces'],glb=it.glb,sha256=it.sha,input_hash=it.input)
   summary[k][a]=stat
 table(label+'逐帧',rows);dump(label,summary)
 for a,b in (['FT','LU','FG','LW'] if guard else ['PW','TP','UW','GT']):
  for q in ['overlap_rgb','rho_to_S','overlap_to_S']:
   x,y=[np.array([r[q] for r in rows if r['arm']==t]) for t in (a,b)]
   print(a,b,q,int((x>y).sum()))
if __name__=='__main__':run()
