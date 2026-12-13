from evidence import *
import csv,shutil,time
dest=r/'交付';data=dest/'data'
for folder in ['models','rgb','blend','views','data']:(dest/folder).mkdir(exist_ok=True,parents=True)
def paste(im):
 a=np.zeros((480,640)+im.shape[2:],im.dtype);a[:H,:W]=im;return a
def mean(x):return float(np.mean(x,dtype='d'))
def record(k,j):
 if k=='drill':
  f=lm/'rgb'/f'{j:06}.png';rgb=load(f)[:,:,::-1];mask=load(lm/'mask_visib'/f'{j:06}_000000.png')>0
  depth=load(lm/'depth'/f'{j:06}.png').astype('f')
  true_z=read(lm/'scene_gt.json')[str(j)][0]['cam_t_m2c'][2]
  valid=(cv.erode(mask.astype('uint8'),None)>0)&(cv.erode(depth,None)>0)&((cv.dilate(depth,None)-cv.erode(depth,None))<26)&(abs(depth-true_z)<175)
 else:
  f=s/fn(k,j);rgb=paste(cv.resize(load(f),(W,H),interpolation=cv.INTER_AREA)[:,:,::-1])
  mask=paste(cv.resize(load(s/fn(k,j,'masks_rgb')),(W,H),interpolation=cv.INTER_AREA)>127)
  rawd=raw(k,j);u,v,z=rawd.T;x=np.rint(u).astype(int);y=np.rint(v).astype(int)
  use=(x>=0)&(x<W)&(y>=0)&(y<H)&(z>=155)&(z<=380)
  x,y,z=x[use],y[use],z[use]
  ix=y*640+x;denom=np.bincount(ix,minlength=640*480)
  depth=(np.bincount(ix,z,minlength=640*480)/np.maximum(denom,1)).reshape(480,640).astype('f')
  good=(depth>0)&(sd(mask)>2.5)
  # Reject unsupported measurements. Never fill a missing reference pixel.
  _,ids=ndimage.distance_transform_edt(~good,return_indices=True)
  med=cv.medianBlur(depth[tuple(ids)],5)
  valid=good&(abs(depth-med)<3.5)&(cv.boxFilter(good.astype('f'),-1,(7,7),normalize=False)>=4)
 return f,rgb,mask,depth,valid
def edges(x):
 v=cv.cvtColor(x,cv.COLOR_RGB2GRAY).astype('f')
 return np.hypot(cv.Sobel(v,-1,1,0,ksize=3),cv.Sobel(v,-1,0,1,ksize=3))/8.
def pack(path,rgb,m):
 cv.imencode('.png',np.dstack([rgb[:,:,::-1],m.astype('uint8')*255]))[1].tofile(dest/'views'/path)
def stats(shots,arms):
 return {a:{key:mean([t['values'][a][key] for t in shots]) for key in shots[0]['values'][a]} for a in arms}
def run(k,ver,variants):
 info={};obs={};cams={};shots=[]
 for a in variants:
  key=k+'-'+a;p=r/ver/key;main=r/'run1'/key
  if ver=='direct':
   if a=='S':main=p
   else:p=r/'center'/key
  b=read(p/'build-seal.json');v=read(p/'verify-seal.json');cam=read(p/'cameras.json')
  assert b['appcontainer'] and v['appcontainer']
  for f,h in b['outputs'].items():assert sha(main/f)==h
  for f,h in v['outputs'].items():assert sha(p/f)==h
  assert v['input']['model.glb']==sha(p/'model.glb')==b['outputs']['model.glb']
  assert sha(p/'cameras.json')==v['input']['cameras.json']
  assert b['input']['evidence.npz']==sha(r/'evidence'/k/(a+'.npz'))
  assert [x['frame'] for x in cam['cameras']]==cfg[k]['hold']
  ev=read(r/'evidence'/k/(a+'.json'))
  meta=read(main/'report.json');readback=read(p/'verify.json')
  assert meta['nonmanifold']==0 and meta['vertices']==readback['readback_vertices'] and meta['faces']==readback['faces']
  info[a]=dict(vertices=meta['vertices'],faces=meta['faces'],seconds=meta['time_s'],lowColor=meta['lowColor']/meta['vertices']*100,extent=readback['extents_mm'],depth_used=ev['depth_pct'],mm_per_asset_m=cam['mm_per_asset_m'],input_sha=ev['hash'],glb_sha=b['outputs']['model.glb'])
  cams[a]=cam
  if ver=='run1' or (ver=='center' and a in 'WOV'):
   for sub,ext in [('models','glb'),('blend','blend')]:
    q=dest/sub/(key+'.'+ext);shutil.copyfile(main/('model.'+ext),q)
    assert sha(q)==b['outputs']['model.'+ext]
  with np.load(p/'observed.npz') as f:obs[a]={q:f[q] for q in ['rgb','depth']}
 for i,j in enumerate(cfg[k]['hold']):
  photo,rgb,m,d,valid=record(k,j);tag=f'{k}-{j:04}'
  if ver in ('run1','bonus'):
   copy=dest/'rgb'/(tag+'.png');shutil.copyfile(photo,copy);assert sha(photo)==sha(copy)
  x,y,w,h=cv.boundingRect(m.astype('uint8'));z={a:obs[a]['depth'][i] for a in variants}
  allhit=np.logical_and.reduce([z[a]>0 for a in variants])
  common=allhit&valid;appearance=cv.erode((allhit&m).astype('uint8'),np.ones((5,5),'uint8'))>0
  assert common.sum()>400 and appearance.sum()>1500,(k,j,common.sum(),appearance.sum())
  gt=edges(rgb)[appearance]
  opened=cv.morphologyEx(m.astype('uint8'),cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(19,19)))
  thin=m&(opened==0)
  assert thin.sum()>0
  rec=dict(frame=j,tag=tag,bbox=[x,y,w,h],crop=[x+w/2,y+h/2,int(round(max(w,h)*1.19))],native=[f*(1 if k=='drill' else 3) for f in [w,h]],visible=int(m.sum()),valid=int(valid.sum()),common=int(common.sum()),color_pixels=int(appearance.sum()),values={})
  for a in variants:
   p=z[a]>0;err=abs(z[a]-d);cm=obs[a]['rgb'][i];edge=edges(cm)[appearance]
   scores=dict(iou=100*int((m&p).sum())/int((m|p).sum()),mae=mean(err[common]),p90=float(np.percentile(err[common],90)),signed=mean((z[a]-d)[common]),hit5=mean((p&(err<=5))[valid])*100,missing=100*int((m&~p).sum())/int(m.sum()),extra=100*int((p&~m).sum())/int(m.sum()),rgb=mean(abs(rgb[appearance].astype('f')-cm[appearance])),gradient_ratio=100*mean(edge)/max(mean(gt),.01),gradient_error=mean(abs(gt-edge)))
   scores.update(thin_recall=100*mean(p[thin]),thin_pixels=int(thin.sum()))
   rec['values'][a]=scores
   if ver in ('center','bonus','direct'):
    key=('direct-' if ver=='direct' else '')+tag+'-'+a
    col=np.zeros_like(rgb);col[m&p]=[128,138,138];col[p&~m]=[216,85,42];col[m&~p]=[42,115,210]
    pack(key+'-edge.png',col,m|p)
    pack(key+'-base.png',cm,p)
    col[p]=[199,200,194];alpha=np.minimum(err[common]/10,1)[:,None]
    col[common]=[20,112,99]*(1-alpha)+[226,89,37]*alpha;pack(key+'-z.png',col,p)
  shots.append(rec)
 obj=dict(k=k,name={'lucy':'带翼雕像','dragon':'盘龙','drill':'电钻'}[k],shots=shots,rigs=cams,info=info,stats=stats(shots,variants),arms=variants)
 return obj
def do(ver,keys,final):
 f=ver if final else ver+'-preview'
 results=[]
 for k in keys:
  variants='AKBCL' if k=='drill' else ('AKBCRTL' if not final else 'AKBCRTLPHJ')
  if ver=='center' and k in lf:variants+='W'
  if ver=='center' and k=='drill':variants+='OV'
  if ver=='bonus':variants='CHJW'
  if ver=='direct':variants='CHWS'
  it=run(k,ver,variants)
  print(ver,k,'valid',sum(t['valid'] for t in it['shots']),'common',sum(t['common'] for t in it['shots']),flush=True)
  for a,met in it['stats'].items():print(a,*[round(met[q],3) for q in ['iou','mae','hit5','rgb','gradient_error','missing']],flush=True)
  results.append(it)
 (data/(f+'.json')).write_text(json.dumps(results,indent=1,ensure_ascii=False),'utf8')
 with (data/(f+'.csv')).open('w',encoding='utf-8-sig',newline='') as file:
  wr=csv.writer(file);wr.writerow(['subject','frame','arm','visible','valid','common','color_pixels']+list(next(iter(results[0]['shots'][0]['values'].values()))))
  for item in results:
   for row in item['shots']:
    for a,v in row['values'].items():wr.writerow([item['k'],row['frame'],a,row['visible'],row['valid'],row['common'],row['color_pixels'],*v.values()])
if __name__=='__main__' and 'direct' in sys.argv:
 do('direct',lf,True)
elif __name__=='__main__' and 'bonus' in sys.argv:
 for k in lf:cfg[k]['hold']=read(r/'extra.json')
 do('bonus',lf,True)
elif __name__=='__main__' and 'center' in sys.argv:
 do('center',list(cfg),True)
elif __name__=='__main__':
 do('run1',list(cfg),'test' not in sys.argv)
 do('alt',lf,'test' not in sys.argv)
