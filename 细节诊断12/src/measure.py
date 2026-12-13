"""Compare variants on fixed, measured frames. No changes to the benchmark or production mesh."""
from ablation import base,r,lf,old
from texture_check import *
from types import SimpleNamespace
output=base/'结果';output.mkdir(exist_ok=True)
def dump(name,obj):(output/(name+'.json')).write_text(json.dumps(obj,indent=1,ensure_ascii=False),'utf8')
def table(name,arr):
 with (output/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=arr[0]);w.writeheader();w.writerows(arr)
def source_check():
 meta={}
 for k in lf:
  with np.load(r/'evidence'/k/'W.npz') as f:ev={q:f[q] for q in f.files}
  col=[]
  for i,j in enumerate(ev['frames']):
   m=ev['sd'][i]>0
   p=raw(k,j);q=cv.undistortPoints(p[:,:2].copy(),K,D,P=ev['K'][i]).reshape(-1,2)
   x,y=np.rint(q).astype('i').T;z=p[:,2]
   keep=(x>=0)&(y>=0)&(x<m.shape[1])&(y<m.shape[0])&(z>155)&(z<380)
   grid=np.zeros(m.shape,'f');grid[y[keep],x[keep]]=z[keep]
   raw_mask=(grid>0)&m
   grid[ev['sd'][i]<=1.8]=0
   _,ix=ndimage.distance_transform_edt(grid==0,return_indices=True)
   md=cv.medianBlur(grid[tuple(ix)],5)
   inlier=(grid>0)&(abs(grid-md)<2.6)&(cv.boxFilter((grid>0).astype('f'),-1,(7,7),normalize=False)>=4)
   use=ev['depth'][i]>0
   col.append(np.array([m.sum(),raw_mask.sum(),inlier.sum(),(use&inlier).sum(),use.sum()]))
  a=np.sum(col,axis=0);meta[k]=dict(foreground=int(a[0]),**dict(zip(['raw_unique_percent','inlier_percent','inlier_and_used_percent','used_after_propagation_percent'],(a[1:]/a[0]*100).tolist())))
 for k in cfg:
  ref='V' if k=='drill' else 'W';p=r/'center'/(k+'-'+ref)
  o=read(p/'report.json')
  f=dest/'models'/(k+'-'+ref+'.glb');b=f.read_bytes();g=json.loads(b[20:20+int.from_bytes(b[12:16],'little')])
  meta.setdefault(k,{}).update(arm=ref,edge_step_mm=o['scale']*1.65/(288 if ref=='W' else 144),low_vertex_fraction=o['lowColor']/o['vertices'],textures=len(g.get('textures',[])),attributes=list(g['meshes'][0]['primitives'][0]['attributes']),color_roughness=g['materials'][0].get('pbrMetallicRoughness',{}).get('roughnessFactor'))
 dump('输入检查',meta);print(meta,flush=True)
def observe(k,a):
 if a in ['W','S']:p=r/('center' if a=='W' else 'direct')/(k+'-'+a)
 else:p=base/'jobs'/a/(k+('-S' if a=='M' else '-W'))
 b=read(p/'build-seal.json');v=read(p/'verify-seal.json')
 assert b['appcontainer'] and v['appcontainer']
 for seal in (b,v):
  for f,h in seal['outputs'].items():
   if (p/f).exists():assert sha(p/f)==h
 assert sha(p/'model.glb')==v['input']['model.glb']==b['outputs']['model.glb']
 assert sha(p/'cameras.json')==v['input']['cameras.json']
 assert v['input']['verify.py']==sha(old/'verify.py')
 rep=read(p/'report.json')
 assert rep['nonmanifold']==0 and rep['faces']==read(p/'verify.json')['faces']
 if a not in 'WS':
  assert b['input']['produce.py']==sha(base/'src'/a/'produce.py')
  seed=read(r/('direct' if a=='M' else 'center')/p.name/'build-seal.json')
  if a in 'PTF':assert b['input']['evidence.npz']==sha(base/'probe/evidence'/k/'W.npz')
  elif a=='G':assert b['input']['evidence.npz']==sha(base/'evidence'/k/'W.npz')
  else:assert b['input']['evidence.npz']==seed['input']['evidence.npz']
 with np.load(p/'observed.npz') as f:return SimpleNamespace(z=f['depth'],n=f['normals'],c=f['rgb'],meta=rep,cam=read(p/'cameras.json'),glb=str(p.relative_to(base.parent)/'model.glb'),sha=b['outputs']['model.glb'],input=b['input']['evidence.npz'])
def summarize(arms):
 rows=[];summary={}
 for k in lf:
  obs={a:observe(k,a) for a in arms}
  for a,it in obs.items():
   for ca,cw in zip(it.cam['cameras'],obs['W'].cam['cameras']):
    for name in ['R','t','K','frame','dist']:assert np.allclose(ca[name],cw[name])
   assert abs(it.cam['mm_per_asset_m']-1000)<1e-6
  for j,fr in enumerate(cfg[k]['hold']):
   _,rgb,m,d,valid=record(k,fr)
   common=np.logical_and.reduce([m]+[t.z[j]>0 for t in obs.values()])
   inside=sd(common)>6
   target=field(rgb.astype('f'))[inside]
   def top(q,t=.15):
    n=max(1,int(t*len(q)))
    ix=np.zeros(len(q),bool);ix[np.argpartition(q,-n)[-n:]]=True
    return ix
   for a,it in obs.items():
    im=it.z[j];p=im>0;err=abs(im-d)
    u=field(it.n[j])[inside];photo=field(it.c[j].astype('f'))[inside]
    delta=abs(im-obs['W'].z[j])[inside]
    row=dict(subject=k,frame=fr,arm=a,interior=int(inside.sum()),iou=100*mean(p&m)/mean(p|m),hit5=100*mean((p&(err<=5))[valid]),spearman=float(spearmanr(u,target).statistic),color_spearman=float(spearmanr(photo,target).statistic),delta_W_med_mm=float(np.median(delta)),delta_W_over1=100*mean(delta>1.),delta_W_p90=float(np.percentile(delta,90)))
    for t in [10,15,20]:row['overlap'+str(t)]=100*mean(top(target,t/100)[top(u,t/100)])
    rows.append(row)
  summary[k]={}
  for a,it in obs.items():
   z=[row for row in rows if row['arm']==a and row['subject']==k]
   stat={q:mean([v[q] for v in z]) for q in list(z[0])[3:]}
   step=.30 if a in 'SM' else it.meta['scale']*1.65/(432 if a=='X' else 288)
   stat.update(step_mm=step,vertices=it.meta['vertices'],faces=it.meta['faces'],glb=it.glb,sha256=it.sha,input_hash=it.input)
   summary[k][a]=stat
   print(k,a,*[round(stat[x],3) for x in ['iou','spearman','overlap15','hit5','color_spearman','delta_W_med_mm','delta_W_p90','delta_W_over1','vertices']])
 table('逐帧对照',rows);dump('平均与文件',summary)
 for a in arms:
  other=[v for v in rows if v['arm']==a];ref=[v for v in rows if v['arm']=='W']
  print(a,'better than W',[(q,int(sum(x[q]>y[q] for x,y in zip(other,ref)))) for q in ['spearman','overlap15','iou']])
if __name__=='__main__':
 if 'inputs' in sys.argv: source_check()
 else:summarize(sys.argv[1] if len(sys.argv)>1 else 'WDNXGSM')
