"""No photograph is edited. These are proxy-surface visibility counts, not reconstruction accuracy."""
import json,math,sys,itertools
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
D=HERE/(sys.argv[1] if len(sys.argv)>1 else 'capture09-9ff1b888cf')
poses=json.loads((D/'poses.json').read_text('utf8'));views=poses['views']
with np.load(D/'traces.npz',allow_pickle=False) as z:
    grp=z['groups'];P=z['pos'];seen=z['seen'];cos=z['cosine']
idx={v[0]:i for i,v in enumerate(views)}
orig=['ref7','ref6','ref5','ref4']
side=['90_5','180_5','270_5','315_5']
high=['30_40','135_40','225_40','315_40']
ring=lambda e:[str(a)+'_'+str(e) for a in range(0,360,15)]
sets=dict(original=orig,duplicates=orig*3,plus4side=orig+side,plus4high=orig+high,plus8=orig+side+high,
    plus8top=orig+side+high+['0_75'],even8=[str(a)+'_5' for a in range(0,360,45)],flat12=ring(5)[::2],
    twoSix=ring(5)[::4]+ring(40)[2::4],guided12=[str(a)+'_5' for a in range(0,360,45)]+high,
    ring24=ring(5),two48=ring(5)+ring(40),three72=ring(5)+ring(25)+ring(40),up72=ring(5)+ring(40)+ring(60))
def summarize(limit,full):
    logical=seen&(cos>=limit)
    support=logical[4:].any(0)
    tags=[t for t in poses['counts'] if full or t=='body']
    masks={t:(grp==t)&support for t in tags}
    results={}
    for key,items in sets.items():
        ids=sorted({idx[k] for k in items})
        coverage=logical[ids].sum(0)
        dual=np.zeros(len(P),bool)
        rays={}
        for j in ids:
            d=views[j][-3:]-P;rays[j]=(d/np.linalg.norm(d,axis=1)[:,None]).astype('f')
        for i,j in itertools.combinations(ids,2):
            remain=np.flatnonzero(logical[i]&logical[j]&~dual)
            if not len(remain):continue
            val=np.einsum('ij,ij->i',rays[i][remain],rays[j][remain])
            dual[remain[(val>=math.cos(math.radians(75)))&(val<=math.cos(math.radians(15)))]]=True
        results[key]={}
        for t,mask in masks.items():
            c=coverage[mask];total=len(c)
            if total==0:continue
            results[key][t]=dict(n=total,one=round(100*np.mean(c>0),1),two=round(100*np.mean(dual[mask]),1),three=round(100*np.mean(c>=3),1))
    out=dict(views=sets,results=results)
    if full:
        best={}
        for name,m in masks.items():
            known=logical[:4].any(0)
            gain=(logical[:,m]&(~known[m])).sum(1)/m.sum()
            ratio=logical[:,m].mean(1)
            order=lambda a:[(views[i][0],round(100*a[i],1)) for i in np.argsort(-a) if i>=4][:5]
            best[name]=dict(broadest=order(ratio),new=order(gain),photo={k:round(ratio[idx[k]]*100,1) for k in orig},proposed={k:round(ratio[idx[k]]*100,1) for k in side+high})
        out['detailViews']=best
    return out
out=summarize(.4,True)
out['sensitivity']={str(x):summarize(x,False)['results'] for x in (.27,.55)}
(D/'report.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),'utf8')
print({k:v['body'] for k,v in out['results'].items()})
for k,v in out['detailViews'].items():print(k,v['broadest'][0],v['new'][0],*[out['results'][j][k]['one'] for j in ('original','plus4side','plus4high','plus8','three72')])
print('sensitivity',[(lim,[ver[k]['body']['one'] for k in ['original','plus4side','plus4high','plus8','three72']]) for lim,ver in out['sensitivity'].items()])
