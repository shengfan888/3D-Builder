"""Read only the seven specified images; write only numeric metrics, metadata and logs."""
import os
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
from pathlib import Path
import argparse, sys, csv, json, time, hashlib, platform
import cv2 as cv
import pycolmap as pc
import numpy as np

ROOT = Path(__file__).resolve().parent
DEFAULT = Path(__file__).resolve().parents[1] / "private-input"
NAMES = (
    "ref-01.png",
    "ref-02.png",
    "ref-03.png",
    "ref-04.jpg",
    "ref-05.jpg",
    "ref-06.jpg",
    "ref-07.jpg",
)
# Manually specified conservative polygons around the three subjects as a group.
# Excludes most wall, the separate small prop on the left, most plinth & laptop.
# Interior gaps are not silhouette masks. The auxiliary prop box is diagnostic only.
ROI = {
    4: [(155,870),(180,585),(340,350),(420,365),(460,150),(620,165),(685,341),
        (794,730),(877,1005),(799,1140),(454,1090),(202,948)],
    5: [(40,1120),(70,838),(114,619),(241,325),(425,395),(541,250),(671,298),
        (812,780),(795,1015),(688,1112),(319,1151),(158,1154)],
    6: [(236,889),(327,525),(385,210),(535,182),(708,230),(696,373),
        (1045,837),(1040,1026),(822,950),(738,1119),(409,1103),(287,997)],
    7: [(60,966),(105,655),(270,299),(441,93),(541,128),(551,269),(813,258),
        (885,665),(876,1066),(644,1105),(576,1043),(377,1131),(175,1122)],
}
PROP = {4:(0,963,163,1190),5:(0,921,137,1150),6:(0,919,165,1198),7:(0,882,142,1102)}
SEED = 4172
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
np.set_printoptions(precision=4)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def csvout(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def fixed(v):
    return round(float(v), 6) if np.isfinite(v) else None

def jsonout(path,obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False),encoding="utf-8")

def read_inputs(folder, out):
    allimg, items = {}, []
    for i,name in enumerate(NAMES,1):
        raw = (folder / name).read_bytes()
        a = cv.imdecode(np.frombuffer(raw,dtype=np.uint8), cv.IMREAD_COLOR | cv.IMREAD_IGNORE_ORIENTATION)
        if a is None:
            raise RuntimeError(f"decode failed: {name}")
        h,w = a.shape[:2]
        assert (w,h) == ((1168,620) if i<=2 else (1328,700) if i==3 else (1080,1440)), (name,w,h)
        a.flags.writeable = False
        allimg[i] = a
        items.append(dict(number=i,name=name,width=w,height=h,bytes=len(raw),sha256=digest(raw)))
    csvout(out/"inputs.csv",items)
    return allimg,items

def sample(a,x,y):
    # Interpolate individual point values without generating a resized image.
    X,Y = np.floor(x).astype(int),np.floor(y).astype(int)
    X,Y = np.clip(X,0,a.shape[1]-2),np.clip(Y,0,a.shape[0]-2)
    dx,dy = np.clip(x-X,0,1)[:,None],np.clip(y-Y,0,1)[:,None]
    return ((1-dy)*((1-dx)*a[Y,X]+dx*a[Y,X+1])+dy*((1-dx)*a[Y+1,X]+dx*a[Y+1,X+1]))

def register(images, out):
    # Independent x/y stretch vs a shared scale. Fit even-checkerboard samples and
    # use odd-checkerboard samples only for evaluation. Starts are coarse visual ROI guesses.
    records=[]
    for i,init in enumerate(([300,930,360,365],[745,894,278,435],[539.5,719.5,1080,1440]),1):
        side = 640 if i==3 else 560
        d = np.arange(4,side-4)
        rows,cols = np.meshgrid(d,d)
        rng = np.random.default_rng(81+i)
        def fetch(parity,count):
            ids = rng.choice(np.flatnonzero((rows+cols)%2==parity),count,replace=False)
            x,y = cols.ravel()[ids],rows.ravel()[ids]
            return (x+.5)/side-.5,(y+.5)/side-.5,images[i][y+44,x+16].astype(float)
        train,test = fetch(0,2304),fetch(1,45000)
        def predicted(p,a,s):
            x,y,_ = s
            return sample(a,p[0]+x*p[2],p[1]+y*p[-1])
        for method in ("independent_xy","same_scale"):
            p=np.array(init,dtype=float) if method=="independent_xy" else np.array([*init[:2],min(1080,np.mean(init[2:]))])
            # Penalty for requesting content outside the source, including in equal-scale control.
            def cost(q):
                if min(q[2:])<100 or q[2]>1081 or q[-1]>1441:
                    return np.inf
                over = max(0,(q[2]-1)/2-q[0],q[0]+(q[2]-1)/2-1079,
                           (q[-1]-1)/2-q[1],q[1]+(q[-1]-1)/2-1439)
                return np.mean((predicted(q,images[7],train)-train[2])**2)+10*over**2
            for step in 8/(2.**np.arange(11)):
                for _ in range(2):
                    for dim in range(len(p)):
                        delta=np.zeros_like(p)
                        delta[dim]=step*(2 if dim>=2 else 1)
                        best=min((cost(p+j*delta),abs(j),j) for j in (-2,-1,0,1,2))[-1]
                        p += best*delta
            for ref in (7,6):
                pred = predicted(p,images[ref],test)
                obs=test[2]
                rec=dict(panel=i,reference=ref,model=method,side_px=side,
                         x0=fixed(p[0]+.5-p[2]/2),y0=fixed(p[1]+.5-p[-1]/2),
                         source_width=fixed(p[2]),source_height=fixed(p[-1]),
                         stretch_pct=fixed(100*(p[-1]/p[2]-1)),test_pixels=len(pred),
                         pearson=fixed(np.corrcoef(pred.ravel(),obs.ravel())[0,1]),
                         mae_8bit=fixed(np.mean(np.abs(pred-obs))))
                records.append(rec)
                print("REG",rec)
    csvout(out/"registration.csv",records)
    return records

def inside(i,points):
    if i not in ROI: return np.ones(len(points),dtype=bool)
    contour=np.asarray(ROI[i],dtype=np.float32)
    return np.array([cv.pointPolygonTest(contour,(float(x),float(y)),False)>=0 for x,y in points],dtype=bool)

def prop(i,points):
    if i not in PROP: return np.zeros(len(points),dtype=bool)
    x0,y0,x1,y1=PROP[i]
    x,y=points.T
    return (x>=x0)&(x<x1)&(y>=y0)&(y<y1)

def geom(p,q):
    n=len(p)
    H=F=None
    mh=mf=None
    # Explicitly skip tiny sets so a minimal exact fit of 4 points is not counted as evidence.
    if n>=8:
        cv.setRNGSeed(SEED)
        H,mh=cv.findHomography(p,q,cv.RANSAC,3.,maxIters=5000,confidence=.999)
        cv.setRNGSeed(SEED)
        F,mf=cv.findFundamentalMat(p,q,cv.FM_RANSAC,1.5,.999,5000)
    goodh=mh.ravel().astype(bool) if H is not None else np.zeros(n,dtype=bool)
    goodf=mf.ravel().astype(bool) if F is not None else np.zeros(n,dtype=bool)
    return goodh,goodf,dict(H_matrix=None if H is None else H.tolist(),
                            F_matrix=None if F is None else F.tolist())

def colmap(p,q,s1,s2,prior=False,factor=1.0):
    if len(p)<8:
        return "SKIPPED_LT8",0
    def camera(k,size):
        w,h=size
        cam=pc.Camera.create_from_model_name(k,"PINHOLE",float(max(w,h))*factor,w,h)
        cam.has_prior_focal_length = prior
        return cam
    o=pc.TwoViewGeometryOptions()
    o.ransac.random_seed=SEED
    o.ransac.num_threads=1
    o.ransac.max_error=3
    o.compute_relative_pose=False
    # The Python signature advertises None, but 4.2.1 rejected an omitted matches argument.
    k=np.arange(len(p),dtype=np.uint32)
    v=pc.estimate_two_view_geometry(camera(1,s1),p,camera(2,s2),q,np.stack([k,k],axis=1),o)
    return pc.TwoViewGeometryConfiguration(v.config).name, len(v.inlier_matches)

def pairs(images,out):
    # Only the photographic left panels are used from comparison sheets.
    src={i:(a[44:44+(640 if i==3 else 560),16:16+(640 if i==3 else 560)] if i<4 else a)
         for i,a in images.items()}
    sets=[(1,7),(2,7),(3,7),(4,5),(4,6),(4,7),(5,6),(5,7),(6,7)]
    reports=[]
    keycounts=[]
    detail=[]
    for label,obj,norm in (("SIFT",cv.SIFT_create(nfeatures=2400),cv.NORM_L2),
                           ("ORB",cv.ORB_create(nfeatures=2400),cv.NORM_HAMMING)):
        features={}
        for i,a in src.items():
            keys,ds=obj.detectAndCompute(cv.cvtColor(a,cv.COLOR_BGR2GRAY),None)
            pt=np.array([k.pt for k in keys])
            features[i]=(pt,ds,inside(i,pt))
            keycounts.append(dict(method=label,image=i,total=len(keys),in_roi=int(features[i][2].sum())))
        for a,b in sets:
            for scope in ("all","subject_roi"):
                def feat(i):
                    pts,desc,msk=features[i]
                    return (pts,desc) if scope=="all" else (pts[msk],desc[msk])
                kp1,d1=feat(a)
                kp2,d2=feat(b)
                bf=cv.BFMatcher(norm)
                fw=bf.knnMatch(d1,d2,k=2)
                bw=bf.knnMatch(d2,d1,k=2)
                for ratio in (.75,.85):
                    accepted=[m for m,k in fw if m.distance<ratio*k.distance]
                    back={(m.trainIdx,m.queryIdx) for m,k in bw if m.distance<ratio*k.distance}
                    hits=[m for m in accepted if (m.queryIdx,m.trainIdx) in back]
                    p=np.ascontiguousarray(kp1[[m.queryIdx for m in hits]],dtype=float)
                    q=np.ascontiguousarray(kp2[[m.trainIdx for m in hits]],dtype=float)
                    mh,mf,mat=geom(p,q)
                    ca,cb=src[a].shape[1::-1],src[b].shape[1::-1]
                    cfg,cinl=colmap(p,q,ca,cb)
                    def flags(i,ps):
                        return inside(i,ps),prop(i,ps)
                    A,X=flags(a,p)
                    B,Y=flags(b,q)
                    sel=A&B
                    dup=a<=3
                    # Do not count collinear same-location SIFT keypoints as separate coverage.
                    cells=np.floor(q[mf]/np.array(cb)*np.array([6,8])).astype(int)
                    row=dict(method=label,scope=scope,ratio=ratio,pair=f"{a}-{b}",
                           group="derived" if dup else "photographs",
                           k1=len(d1),k2=len(d2),forward=len(accepted),mutual=len(p),
                           H=int(mh.sum()),F=int(mf.sum()),F_inside=int((mf&sel).sum()),
                           F_prop_both=int((mf&X&Y).sum()),H_prop_both=int((mh&X&Y).sum()),
                           F_not_H=int((mf&~mh).sum()),F_cells48=len(np.unique(cells,axis=0)),
                           colmap_config=cfg,colmap_inliers=cinl)
                    reports.append(row)
                    print("PAIR",row)
                    detail.append({**row,**mat,"xy1":p.round(4).tolist(),"xy2":q.round(4).tolist(),
                                   "hmask":mh.astype(int).tolist(),"fmask":mf.astype(int).tolist(),
                                   "both_inside":sel.astype(int).tolist(),"prop_both":(X&Y).astype(int).tolist()})
    csvout(out/"keypoints.csv",keycounts)
    csvout(out/"pairs.csv",reports)
    jsonout(out/"pairs-detail.json",detail)
    return reports

def synthetic(out):
    # Numerical correspondences only, not rendered imagery. Known parallel stereo, object stationary.
    rng=np.random.default_rng(1341)
    n=300
    xyz=rng.uniform([-0.75,-.52,3.],[.75,.52,6.],(n,3))
    e1,e2=rng.normal(size=(2,n,2))
    r=[]
    for shape in ("volume","plane"):
        v=xyz.copy()
        if shape=="plane":v[:,2]=4.5
        for baseline in (0.,.005,.10,.50):
            for noise in (.1,.6):
                f=1280.
                def pr(M,x):
                    return f*(M[:,:2]-[x,0])/M[:,2:]+[640,480]
                p=pr(v,0)+e1*noise
                q=pr(v,baseline)+e2*noise
                mh,mf,_=geom(p,q)
                cfg,nc=colmap(p,q,(1280,960),(1280,960),True)
                disp=p[:,0]-q[:,0]
                ok=(disp>0)&(baseline>0)
                rel=np.abs((baseline*f/disp[ok])/v[ok,2]-1.)
                row=dict(scene=shape,pairs=n,baseline_m=baseline,noise_sigma_px=noise,
                         expected_median_disparity_px=fixed(np.median(baseline*f/v[:,2])),
                         H=int(mh.sum()),F=int(mf.sum()),colmap_config=cfg,colmap_inliers=nc,
                         positive_depth=int(ok.sum()),within_10pct_of_all=int((rel<=.1).sum()),
                         valid_median_relative_pct=fixed(np.median(rel)*100) if len(rel) else None)
                print("SYNTH",row)
                r.append(row)
    csvout(out/"synthetic.csv",r)
    return r

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,default=DEFAULT)
    parser.add_argument("--out",type=Path,default=ROOT/"results")
    args=parser.parse_args()
    t=time.perf_counter()
    out=args.out.resolve()
    if not out.is_relative_to(ROOT):
        raise ValueError("result directory must be within vision/")
    out.mkdir(exist_ok=True,parents=True)
    meta=dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
              python=sys.version,platform=platform.platform(),cv=cv.__version__,numpy=np.__version__,
              pycolmap=pc.__version__,opencv_threads=cv.getNumThreads(),seed=SEED,
              source_code_sha256=digest(Path(__file__).read_bytes()),
              masks=ROI,prop_regions=PROP,command=sys.argv)
    print("START",meta,flush=True)
    images,items=read_inputs(args.source,out)
    regs=register(images,out)
    metrics=pairs(images,out)
    sims=synthetic(out)
    meta.update(duration_seconds=fixed(time.perf_counter()-t),
        input_bytes_unchanged=all(digest((args.source/m['name']).read_bytes())==m['sha256'] for m in items),
        registration_rows=len(regs),pair_rows=len(metrics),synthetic_rows=len(sims))
    assert meta["input_bytes_unchanged"]
    assert len(regs)==12 and len(metrics)==72 and len(sims)==16
    jsonout(out/"run.json",meta)
    print("DONE",meta)

if __name__=="__main__":
    main()
