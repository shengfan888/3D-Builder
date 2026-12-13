"""Unseen replication views. Use only B,C,D in this support and keep these metrics separate from the primary set."""
import score as sc
from score import root,read,out,sha,pack,avg,iou,load
import cv2 as cv, numpy as np,shutil,json,csv
from extra import ids
sc.arms='BCD'
def compute(k,id):
 p=root/'source/test'/f'{id:06}';gt=read(p/'scene_gt.json');cal=read(p/'scene_camera.json');frames=read(p/'extra.json')
 obs={};rigs={};shots=[];files={};info={}
 for a,b in zip('BCD','BCC'):
  folder=root/('s3' if a=='D' else 's3base')/(k+'-'+b)
  rig=read(folder/'cameras.json');rigs[a]=rig
  check=read(folder/'verify-seal.json');build=read(folder/'build-seal.json')
  assert build['appcontainer'] and check['appcontainer']
  assert sha(folder/'model.glb')==check['input']['model.glb']==build['outputs']['model.glb']
  assert sha(folder/'observed.npz')==check['outputs']['observed.npz']
  assert sha(folder/'cameras.json')==check['input']['cameras.json']
  assert [s['frame'] for s in rig['cameras']]==frames
  if a=='D':
   for ext,sub in [('glb','models'),('blend','source_blend')]:
    dest=out/sub/f'{k}-D.{ext}';shutil.copyfile(folder/('model.'+ext),dest)
    assert sha(dest)==build['outputs']['model.'+ext]
    files[dest.relative_to(out).as_posix()]=sha(dest)
  obs[a]=dict(np.load(folder/'observed.npz'))
  t=read(folder/'report.json');v=read(folder/'verify.json');assert t['nonmanifold']==0 and t['vertices']==v['readback_vertices'] and t['faces']==v['faces']
  info[a]=dict(vertices=t['vertices'],faces=t['faces'],low=100*t['lowColor']/t['vertices'],extent=v['extents_mm'],duration=t['time_s'],factor=rig['mm_per_asset_m'])
 for j,idx in enumerate(frames):
  s=str(idx);tag=f'{k}-{idx:06}';png=f'{idx:06}.png'
  img=load(p/'rgb'/png)[:,:,::-1];dest=out/'rgb'/(tag+'.png');shutil.copyfile(p/'rgb'/png,dest)
  files[dest.relative_to(out).as_posix()]=sha(dest)
  m=load(p/'mask_visib'/f'{idx:06}_000000.png')>0
  x,y,w,h=cv.boundingRect(m.astype('uint8'));d=load(p/'depth'/png).astype('f')*cal[s]['depth_scale'];z=gt[s][0]['cam_t_m2c'][2]
  valid=cv.erode(m.astype('uint8'),None).astype(bool)&(cv.erode(d,None)>0)&(cv.dilate(d,None)-cv.erode(d,None)<26)&(np.abs(d-z)<120)
  ds={a:obs[a]['depth'][j] for a in sc.arms}
  common=np.logical_and.reduce([valid]+[ds[a]>0 for a in sc.arms])
  frame=dict(key=k,id=idx,tag=tag,bbox=[x,y,w,h],crop=[x+w/2,y+h/2,round(max(w,h)*1.31)],gt=int(m.sum()),valid=int(valid.sum()),common=int(common.sum()),metrics={})
  for a in sc.arms:
   pred=ds[a]>0;diff=abs(ds[a]-d);e=diff[common];rgb=obs[a]['rgb'][j]
   sd=float(100*np.sum((diff<=5)&pred&valid)/valid.sum())
   frame['metrics'][a]=dict(iou=iou(pred,m),mae=avg(e),median=float(np.median(e)),p90=float(np.percentile(e,90)),signed=avg((ds[a]-d)[common]),rgb=avg(abs(rgb[common].astype('f')-img[common])),within5=sd)
   fr=tag+'-'+a;pack(fr,rgb,pred)
   col=np.zeros_like(rgb);col[pred&m]=[122,132,135];col[pred&~m]=[218,77,31];col[m&~pred]=[17,123,209]
   pack(fr+'-edge',col,pred|m)
   col[pred]=[171,176,174]
   coef=((np.minimum(12.,diff[common]))/12.)[:,None]
   col[common]=np.array([30,113,121])*(1-coef)+coef*np.array([255,158,75])
   col[~pred]=0
   pack(fr+'-z',col,pred)
  shots.append(frame)
 return dict(k=k,id=id,shots=shots,rigs=rigs,info=info,files=files,stats=sc.summary([f['metrics'] for f in shots]))
if __name__=='__main__':
 items=[compute(k,id) for k,id in ids.items()]
 allviews=[s for it in items for s in it['shots']]
 metrics=[f['metrics'] for f in allviews]
 result=dict(items=items,overall=sc.summary(metrics))
 for it in items+[dict(k='ALL',stats=result['overall'])]:
  print(it['k'],{a:[round(v,3) for v in row.values()] for a,row in it['stats'].items()})
 print('winner counts',[(a+b,*[sum((f[a][q]-f[b][q])*sign>0 for f in metrics) for q,sign in [('mae',1),('iou',-1),('within5',-1)]]) for a,b in ['BC','CD','BD']])
 (out/'data/extra.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
 with (out/'data/extra.csv').open('w',encoding='utf-8-sig',newline='') as stream:
  w=csv.writer(stream);w.writerow(['object','frame','arm','gt','valid','common']+list(allviews[0]['metrics']['B']))
  for f in allviews:
   for a in sc.arms:w.writerow([f['key'],f['id'],a,f['gt'],f['valid'],f['common']]+list(f['metrics'][a].values()))
