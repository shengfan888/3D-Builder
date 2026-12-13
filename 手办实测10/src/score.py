"""Paired tests on snapshots recovered from the actual GLB. This step has no authority to modify outputs."""
from pathlib import Path
import numpy as np,cv2 as cv,json,hashlib,shutil,csv
from evidence import root,read,load,sha
out=root/'交付'
for sub in ['rgb','views','models','data','source_blend']: (out/sub).mkdir(exist_ok=True,parents=True)
arms='AKBC'
def iou(a,b):return float(100*(a&b).sum()/np.sum(a|b))
def avg(a):return float(np.mean(a,dtype=np.float64))
def summary(items):
 return {a:{q:avg([r[a][q] for r in items]) for q in items[0][a]} for a in arms}
def pack(path,c,m):
 arr=np.dstack([np.uint8(c.clip(0,255))[:,:,::-1],m.astype('uint8')*255])
 cv.imencode('.png',arr)[1].tofile(out/'views'/(path+'.png'))
def runs(k,name,id):
 src=root/'source/test'/f'{id:06}'
 split=read(src/'split.json');assert len(set(split['hold']+split['fit']))==38
 calibration=read(src/'scene_camera.json');gt=read(src/'scene_gt.json')
 obs={};info={};shots=[];rigs={};files={}
 for a in arms:
  key=k+'-'+a;p=root/'r2'/key
  seal=read(p/'build-seal.json');check=read(p/'verify-seal.json')
  assert seal['appcontainer'] and check['appcontainer']
  assert check['input']['model.glb']==seal['outputs']['model.glb']
  assert sha(root/'evidence'/k/(a+'.npz'))==seal['input']['evidence.npz']
  for f,h in {**seal['outputs'],**check['outputs']}.items():assert h==sha(p/f)
  assert sha(p/'cameras.json')==check['input']['cameras.json']
  rigs[a]=rig=read(p/'cameras.json')
  assert [c['frame'] for c in rig['cameras']]==split['hold']
  t=read(p/'report.json');v=read(p/'verify.json')
  assert not t['nonmanifold'] and t['vertices']==v['readback_vertices'] and t['faces']==v['faces']
  info[a]=dict(vertices=t['vertices'],faces=t['faces'],low=100*t['lowColor']/t['vertices'],extent=v['extents_mm'],duration=t['time_s'],factor=rig['mm_per_asset_m'],mm=rig['training_pose_median_mm'],deg=rig['training_rotation_median_deg'])
  obs[a]=dict(np.load(p/'observed.npz'))
  for f,folder in [('glb','models'),('blend','source_blend')]:
   dst=out/folder/(key+'.'+f);shutil.copyfile(p/('model.'+f),dst)
   files[dst.relative_to(out).as_posix()]=sha(dst)
  manifests=read(root/'evidence'/k/(a+'.json'))['images']
  if a=='A':ref=manifests
  assert list(manifests)==[f'{i:06}.png' for i in split['fit']]
  for f,m in manifests.items():
   assert ('depth' in m)==(a=='C') and m['rgb']==ref[f]['rgb']==sha(src/'rgb'/f) and m['mask']==ref[f]['mask']
   if a=='C':assert sha(src/'depth'/f)==m['depth']
 depth_valid=100*sum(r['depth_valid'] for r in manifests.values())/sum(r['mask_pixels'] for r in manifests.values())
 for j,idx in enumerate(split['hold']):
  s=str(idx);tag=f'{k}-{idx:06}';png=f'{idx:06}.png'
  img=load(src/'rgb'/png)[:,:,::-1];dest=out/'rgb'/(tag+'.png');shutil.copyfile(src/'rgb'/png,dest)
  files[dest.relative_to(out).as_posix()]=sha(dest)
  m=load(src/'mask_visib'/f'{idx:06}_000000.png')>0
  sam=load(root/'hold'/k/'masks'/png)>0
  x,y,w,h=cv.boundingRect(m.astype('uint8'))
  d=load(src/'depth'/png).astype('f')*calibration[s]['depth_scale']
  z=gt[s][0]['cam_t_m2c'][2]
  valid=cv.erode(m.astype('uint8'),None).astype(bool)&(cv.erode(d,None)>0)&(cv.dilate(d,None)-cv.erode(d,None)<26)&(np.abs(d-z)<120)
  ds={a:obs[a]['depth'][j] for a in arms}
  common=np.logical_and.reduce([valid]+[ds[a]>0 for a in arms])
  delta=(abs(ds['B']-ds['C'])>=2)&common
  same=common&~delta
  n=int(common.sum());assert n>200
  frame=dict(key=k,id=idx,tag=tag,bbox=[x,y,w,h],crop=[x+w/2,y+h/2,round(max(w,h)*1.31)],gt=int(m.sum()),sam=float(iou(m,sam)),valid=int(valid.sum()),common=n,changed=int(delta.sum()),metrics={})
  for a in arms:
   data=obs[a];p=ds[a]>0;diff=abs(ds[a]-d);e=diff[common];rgb=data['rgb'][j]
   cent=data['centered'][j];cent_common=common&(cent>0)
   sd=float(100*np.sum((diff<=5)&p&valid)/valid.sum())
   row=dict(iou=iou(p,m),rgb_iou=iou(p,sam),mae=avg(e),median=float(np.median(e)),p90=float(np.percentile(e,90)),signed=avg((ds[a]-d)[common]),rgb=avg(abs(rgb[common].astype('f')-img[common])),within5=sd,iou_center=iou(cent>0,m),mae_center=avg(abs(cent-d)[cent_common]),changed_sum=float(diff[delta].sum()),stable_sum=float(diff[same].sum()),better_than_B=int((delta&(diff<abs(ds['B']-d))).sum()))
   frame['metrics'][a]=row
   fr=tag+'-'+a
   pack(fr,rgb,p)
   normal=data['normals'][j];light=np.array([-.43,-.6,-.68]);light/=np.linalg.norm(light)
   strength=.34+.58*np.maximum(0,normal@light)+.08*np.maximum(0,-normal[:,:,2])
   clay=strength[:,:,None]*np.array([241,230,213])
   pack(fr+'-clay',clay,p)
   col=np.zeros_like(rgb);col[p&m]=[122,132,135];col[p&~m]=[218,77,31];col[m&~p]=[17,123,209]
   pack(fr+'-edge',col,p|m)
   col[p]=[171,176,174]
   coef=((np.minimum(12.,diff[common]))/12.)[:,None]
   col[common]=np.array([30,113,121])*(1-coef)+coef*np.array([255,158,75])
   col[~p]=0
   pack(fr+'-z',col,p)
  # A map on the B/C common pixels. Signed change of error, not the absolute depth.
  gain=abs(ds['B']-d)-abs(ds['C']-d)
  c=np.zeros_like(img);c[m]=[194,195,191];c[common]=[234,232,223]
  for check,pal in [(gain>=0,[0,118,107]),(gain<0,[201,63,27])]:
   f=check&common;wgt=np.minimum(1,abs(gain[f])[:,None]/4.)
   c[f]=c[f]*(1-wgt)+np.array(pal)*wgt
  pack(tag+'-gain',c,m)
  shots.append(frame)
 stats=summary([f['metrics'] for f in shots])
 return dict(k=k,name=name,id=id,shots=shots,fit=split['fit'],info=info,rigs=rigs,files=files,stats=stats,depth_kept=depth_valid)
def diagnostic(shots):
 n=sum(f['common'] for f in shots);ch=sum(f['changed'] for f in shots)
 print('pixels',n,'changed',ch,round(ch/n*100,2),'pct', 'mae B C changed',*[round(sum(f['metrics'][a]['changed_sum'] for f in shots)/ch,2) for a in 'BC'],'better',round(100*sum(f['metrics']['C']['better_than_B'] for f in shots)/ch,2))
 print('wins for mae,iou,rgb_iou,rgb,within5',[(a+b,*[sum((f['metrics'][a][q]-f['metrics'][b][q])*sign>0 for f in shots) for q,sign in [('mae',1),('iou',-1),('rgb_iou',-1),('rgb',1),('within5',-1)]]) for a,b in ['AK','KB','AB','BC']])
 ss=summary([f['metrics'] for f in shots])
 for a in arms:print(a,*[round(ss[a][key],3) for key in ['iou','rgb_iou','mae','median','p90','signed','rgb','within5','iou_center','mae_center']])
if __name__=='__main__':
 items=[runs(*t) for t in [('cat','粉猫',6),('duck','黄鸭',9),('ape','棕猴',1)]]
 allviews=[s for it in items for s in it['shots']]
 for it in items:
  print(it['k'],'kept',round(it['depth_kept'],1),[round(s['sam'],1) for s in it['shots']])
  diagnostic(it['shots'])
 print('ALL');diagnostic(allviews)
 result=dict(items=items,overall=summary([f['metrics'] for f in allviews]))
 (out/'data/results.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
 with (out/'data/per_view.csv').open('w',encoding='utf-8-sig',newline='') as stream:
  w=csv.writer(stream);w.writerow(['object','frame','arm','gt','valid','common','changed']+list(allviews[0]['metrics']['A']))
  for f in allviews:
   for a in arms:w.writerow([f['key'],f['id'],a,f['gt'],f['valid'],f['common'],f['changed']]+list(f['metrics'][a].values()))
