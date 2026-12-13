"""Use v11 without changing its source. The only labels the builder sees are random-looking IDs, 32 calibrated cutouts and P."""
from pathlib import Path
import sys,json,os,shutil,csv
import numpy as np
import cv2
from 调度 import execute,BASE15,PROJ,HERE,write,read,hashfile
cv2.setNumThreads(2)
base=BASE15/'验证'/'明细'
def where(k):return base/('seat-v2' if k=='seat' else k)
guard=PROJ/'大件实测11'/'src'
fit=[(a*11.25,8) for a in range(32)]+[(11.25+22.5*a,38) for a in range(16)]
hold=[(17,4),(103,12),(211,18),(299,24),(53,46),(251,52)]
sets={'R':[k*4 for k in range(8) for i in range(4)],'S':list(range(32)),'M':list(range(0,32,2))+list(range(32,48))}
def collect(k):
    dest=where(k)/'reference'
    if not (dest/'seal.json').exists():
        execute('ref-'+k,'取轮廓.py',{'reference.npz':BASE15/'原创模型'/('木椅修订' if k=='seat' else '源文件')/(k+'.npz')},dict(fit=fit,hold=hold),dest,4)
    return dict(np.load(dest/'frames.npz',allow_pickle=False))
def prepare(ep,ids,ref):
    masks=[];sizes=[];centers=[]
    for ix in ids:
        m=ref['mask'][ix]
        a=cv2.distanceTransform(m,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)-cv2.distanceTransform(1-m,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        masks.append(a-.5*np.sign(a))
        yy,xx=np.nonzero(m)
        centers.append([xx.mean(),yy.mean()])
        sizes.append(max(np.ptp(xx),np.ptp(yy))+1)
    np.savez_compressed(ep,sd=masks,K=ref['fitK'][ids],R=ref['fitR'][ids],t=ref['fitt'][ids],center=centers,size=sizes,rgb=np.full((32,408,408,3),160,'uint8'))
def single(k,arm,ids,ref):
    dest=where(k)/arm;dest.mkdir(parents=True,exist_ok=True)
    M=dest/'mesh';V=dest/'reopen'
    label='trial'+k+arm
    if not (M/'seal.json').exists():
        ep=dest/'evidence.npz'
        prepare(ep,ids,ref)
        job=dest/'job.json'
        if not job.exists():write(job,dict(id=label,arm='P'))
        execute('mesh-'+k+arm,guard/'guard'/'produce.py',{'job.json':job,'evidence.npz':ep},{},M,4)
    r=read(M/'report.json')
    if not (V/'seal.json').exists():
        cams=[]
        for R,t,K in zip(ref['holdR'],ref['holdt'],ref['holdK']):
            # inverse of the v11 centre, axes and reference metre conversion
            cams.append(dict(R=(R@np.array(r['axes'])).tolist(),t=(R@np.array(r['center'])+t).tolist(),K=K.tolist()))
        cfg=dest/'cameras.json'
        if not cfg.exists():write(cfg,dict(id=label,cameras=cams,mm_per_asset_m=r['scale']*1000/r['export_reference_mm']))
        execute('test-'+k+arm,guard/'verify.py',{'model.glb':M/'model.glb','cameras.json':cfg},{},V,4)
    assert r['nonmanifold']==0 and read(V/'verify.json')['faces']==r['faces']
    src=ref['depth'];pred=np.load(V/'observed.npz')['depth']
    rows=[]
    for i,(a,b) in enumerate(zip(src,pred)):
        yes=(a>0)&(b>0);anyfg=(a>0)|(b>0)
        assert np.isfinite(b).all() and yes.sum()>100
        rows.append(dict(target=k,arm=arm,view=i,az=hold[i][0],el=hold[i][1],IoU=round(100*yes.sum()/anyfg.sum(),5),depthMAE=round(float(100*np.abs(a[yes]-b[yes]).mean()/ref['extent']),5),intersect=int(yes.sum()),union=int(anyfg.sum()),faces=r['faces']))
    return rows
if __name__=='__main__':
    rows=[]
    for k in ['arch','seat']:
        ref=collect(k)
        for arm,ids in sets.items():
            group=single(k,arm,ids,ref);rows.extend(group)
            print(k,arm,[(a,round(float(np.mean([r[a] for r in group])),3)) for a in ['IoU','depthMAE']],flush=True)
            with (base/'留出视角.csv').open('w',encoding='utf-8-sig',newline='') as f:
                t=csv.DictWriter(f,fieldnames=list(rows[0]));t.writeheader();t.writerows(rows)

