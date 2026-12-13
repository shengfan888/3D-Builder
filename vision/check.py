"""Secondary tests on saved correspondences; no image writes. Optional deterministic replay check."""
from run import ROOT, DEFAULT, cv, csvout, sample, digest, SEED, NAMES, fixed, np
import json
from pathlib import Path
import argparse

def main():
    args=argparse.ArgumentParser()
    args.add_argument("--source",type=Path,default=DEFAULT)
    args.add_argument("--out",type=Path,default=ROOT/"results")
    args.add_argument("--compare",type=Path)
    a=args.parse_args()
    folder=a.out.resolve()
    if not folder.is_relative_to(ROOT):
        raise ValueError("result directory must be within vision/")
    empty=dict(status="skip_lt8",affine_support=None,valid_fraction=None,pearson=None,mae_8bit=None,
               feature_stretch_pct=None,suspect_shared_projection=False)
    raw=[(a.source/f).read_bytes() for f in NAMES]
    ims={}
    for i,r in enumerate(raw,1):
        z=cv.imdecode(np.frombuffer(r,dtype=np.uint8),cv.IMREAD_COLOR | cv.IMREAD_IGNORE_ORIENTATION)
        w=560 if i<3 else 640
        ims[i]=z[44:44+w,16:16+w] if i<4 else z
    info=json.loads((folder/"pairs-detail.json").read_text(encoding="utf8"))
    out=[]
    for item in info:
        i,j=map(int,item["pair"].split("-"))
        p=np.array(item["xy1"],dtype=float)
        q=np.array(item["xy2"],dtype=float)
        fmask=np.asarray(item["fmask"],bool)
        assert int(fmask.sum())==item["F"] and sum(item["hmask"])==item["H"]
        row={k:item[k] for k in ("pair","method","scope","ratio","mutual","F","group")}
        # Extra box used only after the first run to investigate right-hand background leakage.
        row["F_corner_56"]=int((fmask&(p[:,0]>=900)&(p[:,1]>=1180)&
                                    (q[:,0]>=800)&(q[:,1]>=1120)).sum()) if (i,j)==(5,6) else None
        if len(p)<8:
            out.append({**row,**empty})
            continue
        cv.setRNGSeed(SEED)
        M,ok=cv.estimateAffine2D(p,q,method=cv.RANSAC,ransacReprojThreshold=3.,
                              maxIters=4000,confidence=.999,refineIters=10)
        if M is None:
            out.append({**row,**{**empty,"status":"skip_affine_error"}})
            continue
        h,w=ims[i].shape[:2]
        hh,ww=ims[j].shape[:2]
        rng=np.random.default_rng(192+i*20+j)
        x=rng.integers(5,w-5,size=5000)
        y=rng.integers(5,h-5,size=5000)
        tx,ty=M@np.array([x,y,np.ones_like(y)])
        valid=(tx>=0)&(tx<ww-1)&(ty>=0)&(ty<hh-1)
        support=float(ok.mean())
        coverage=float(valid.mean())
        stretch=100*(np.linalg.norm(M[:,1])/max(1e-9,np.linalg.norm(M[:,0]))-1)
        corr=mae=None
        suspect=False
        if valid.sum()>=100:
            pred=sample(ims[j],tx[valid],ty[valid])
            obs=ims[i][y[valid],x[valid]].astype(float)
            corr=fixed(np.corrcoef(pred.ravel(),obs.ravel())[0,1])
            mae=fixed(np.abs(pred-obs).mean())
            suspect=bool(support>=.5 and coverage>=.9 and corr is not None and corr>=.95 and mae<=12)
        out.append({**row,"status":"scored" if corr is not None else "skip_overlap",
            "affine_support":fixed(support),"valid_fraction":fixed(coverage),"pearson":corr,"mae_8bit":mae,
            "feature_stretch_pct":fixed(stretch),"suspect_shared_projection":suspect})
    csvout(folder/"source-check.csv",out)
    for r in out:
        if r["pair"]=="5-6" or r["group"]=="derived":
            print("CHECK",r)
    for group in ("derived","photographs"):
        group_rows=[r for r in out if r["group"]==group]
        print(group,len(group_rows),"scored",sum(r["status"]=="scored" for r in group_rows),
              "flagged",sum(r["suspect_shared_projection"] for r in group_rows))
    for r,name in zip(raw,NAMES):
        assert digest(r)==digest((a.source/name).read_bytes())
    if a.compare:
        for name in ("inputs.csv","keypoints.csv","pairs-detail.json","pairs.csv","registration.csv",
                     "synthetic.csv","source-check.csv"):
            a1=digest((folder/name).read_bytes())
            b1=digest((a.compare/name).read_bytes())
            print("REPEAT",name,a1,b1,a1==b1)
            if a1!=b1:raise RuntimeError(f"mismatch {name}")

if __name__=="__main__":
    main()
