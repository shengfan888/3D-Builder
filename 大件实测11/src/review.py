"""Recompute four objective columns from sealed Blender GLB observations and independent camera records.
Run from the review folder with Python, NumPy, OpenCV and SciPy. No build or network is needed."""
from score import *
def replay():
 n=0;seen=set();diff=0
 for ver in ['center','bonus','direct']:
  for item in read(data/(ver+'.json')):
   k=item['k'];arms=item['arms'];z={}
   for a in arms:
    key=k+'-'+a;where=('center' if a!='S' and ver=='direct' else ver)
    p=r/where/key;seal=read(p/'verify-seal.json');b=read(p/'build-seal.json')
    assert seal['appcontainer'] and b['appcontainer']
    assert seal['input']['model.glb']==b['outputs']['model.glb']==item['info'][a]['glb_sha']
    for f,h in seal['outputs'].items():assert sha(p/f)==h
    assert seal['input']['cameras.json']==sha(p/'cameras.json')
    assert [x['frame'] for x in read(p/'cameras.json')['cameras']]==[x['frame'] for x in item['shots']]
    glb=dest/'models'/(key+'.glb')
    if glb.exists():assert sha(glb)==b['outputs']['model.glb']
    with np.load(p/'observed.npz') as obs:z[a]=obs['depth']
   for j,u in enumerate(item['shots']):
    frame=u['frame'];_,_,m,d,valid=record(k,frame)
    assert frame not in cfg[k]['fit']
    hits={a:z[a][j]>0 for a in arms}
    common=np.logical_and.reduce(list(hits.values()))&valid
    assert int(common.sum())==u['common'] and int(valid.sum())==u['valid']
    thin=m&(cv.morphologyEx(m.astype('uint8'),cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(19,19)))==0)
    for a,p in hits.items():
     err=abs(z[a][j]-d)
     rec=dict(iou=100*int((m&p).sum())/int((m|p).sum()),hit5=100*mean((p&(err<=5))[valid]),mae=mean(err[common]),thin_recall=100*mean(p[thin]))
     diff=max(diff,*[abs(v-u['values'][a][q]) for q,v in rec.items()])
     n+=1;seen.add((k,a,frame))
 assert len(seen)==234 and n==270 and diff<1e-6
 print('PASS',len(seen),'unique projections,',n,'table rows, maximum discrepancy',diff)
if __name__=='__main__':replay()
