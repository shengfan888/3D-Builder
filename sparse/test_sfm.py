import sys, os, itertools, json, csv, hashlib, argparse, time
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'vision'))
from run import NAMES,DEFAULT,inside,pc,np,cv,SEED,digest,csvout

arg=argparse.ArgumentParser()
arg.add_argument("--source",type=Path,default=DEFAULT)
arg.add_argument("--out",type=Path,default=here/"trial")
args=arg.parse_args()
out=args.out.resolve()
assert out.is_relative_to(here)
out.mkdir(parents=True,exist_ok=False)
folder=args.source.resolve()
names=list(NAMES[3:])
def inputs():
    return {n:digest((folder/n).read_bytes()) for n in names}
start=time.perf_counter()
before=inputs()
print("INPUTS",before,pc.__version__,"COMMAND",sys.argv,flush=True)
results=[]
pairs=[]
def record():
    csvout(out/"runs.csv",results)
    if pairs:csvout(out/"pairs.csv",pairs)

def inspect(db_path,group):
    db=pc.Database.open(db_path)
    ims=sorted(db.read_all_images(),key=lambda k:k.name)
    if group!='control':assert sorted(k.name for k in ims)==sorted(names)
    print(group,"images",[(k.name,db.num_keypoints_for_image(k.image_id)) for k in ims])
    for i,j in itertools.combinations(ims,2):
        a,b=i.image_id,j.image_id
        m=db.read_matches(a,b)
        tv=db.read_two_view_geometry(a,b)
        v=tv.inlier_matches
        roi=None
        if group!='control':
            roi=0
            if len(v):
                p,q=db.read_keypoints(a)[v[:,0],:2],db.read_keypoints(b)[v[:,1],:2]
                roi=int((inside(4+names.index(i.name),p)&inside(4+names.index(j.name),q)).sum())
        e=dict(group=group,a=names.index(i.name)+4 if i.name in names else i.name,
               b=names.index(j.name)+4 if j.name in names else j.name,
               raw=len(m),verified=len(v),inside_both=roi,cfg=pc.TwoViewGeometryConfiguration(tv.config).name)
        print("PAIR",e)
        pairs.append(e)
    db.close()

def mapping(db_path,label,mode,real=True):
    target=out/label
    target.mkdir()
    cfg=pc.IncrementalPipelineOptions()
    cfg.num_threads=1
    cfg.random_seed=SEED
    cfg.extract_colors=False
    if real:cfg.image_names=names
    if mode>=1:cfg.min_model_size=2
    if mode>=2:
        cfg.min_num_matches=8
        cfg.mapper.init_min_num_inliers=8
        cfg.mapper.init_min_tri_angle=1.
        cfg.mapper.abs_pose_min_num_inliers=8
        cfg.mapper.filter_min_tri_angle=.3
    if mode>=3:
        cfg.triangulation.ignore_two_view_tracks=False
        cfg.triangulation.min_angle=.3
    print(label,cfg,flush=True)
    models=pc.incremental_mapping(db_path,folder if real else target,target,cfg)
    for idx,model in (models.items() if models else [(-1,None)]):
        obs=0
        good=0
        three=0
        ids=[]
        if model is not None:
            three=sum(pt.track.length()>=3 for pt in model.points3D.values())
            for iid in model.reg_image_ids():
                im=model.image(iid)
                ps=np.asarray([k.xy for k in im.points2D if k.has_point3D()])
                ids.append(str(4+names.index(im.name)) if real else str(iid))
                obs+=len(ps)
                if real:good+=int(inside(4+names.index(im.name),ps).sum())
        rec=dict(label=label,model=idx,registered=len(ids),ids=" ".join(sorted(ids)),
                 points=model.num_points3D() if model else 0,track_ge3=three,observations=obs,
                 roi_observations=good if real else None,
                 roi_fraction=round(good/obs,4) if real and obs else None,
                 mean_error_px=model.compute_mean_reprojection_error() if model else None)
        print("RESULT",rec,flush=True)
        results.append(rec)
    record()

def main():
    if hasattr(pc,"set_random_seed"):pc.set_random_seed(SEED)
    control=out/"control.db"
    db=pc.Database.open(control)
    x=pc.SyntheticDatasetOptions()
    x.num_rigs=1
    x.num_frames_per_rig=4
    x.num_points3D=300
    truth=pc.synthesize_dataset(x,db)
    print("TRUTH",x,truth.num_points3D(),flush=True)
    db.close()
    inspect(control,"control")
    mapping(control,"control",1,False)
    db0=out/"real.db"
    opt=pc.FeatureExtractionOptions()
    opt.num_threads=1
    print("EXTRACT",opt,flush=True)
    pc.extract_features(db0,folder,image_names=names,extraction_options=opt,device=pc.Device.cpu)
    mo=pc.FeatureMatchingOptions()
    mo.num_threads=1
    tv=pc.TwoViewGeometryOptions()
    tv.ransac.random_seed=SEED
    tv.ransac.num_threads=1
    print("MATCH",mo,tv,flush=True)
    pc.match_exhaustive(db0,matching_options=mo,verification_options=tv,device=pc.Device.cpu)
    inspect(db0,"real")
    for mode,label in enumerate(["default","small","relax","two"]):
        mapping(db0,label,mode)
    import shutil
    loose=out/"loose.db"
    shutil.copyfile(db0,loose)
    db=pc.Database.open(loose)
    db.clear_matches()
    db.clear_two_view_geometries()
    db.close()
    mo.sift.max_ratio=.9
    tv.min_num_inliers=8
    print("LOOSE",mo,tv,flush=True)
    pc.match_exhaustive(loose,matching_options=mo,verification_options=tv,device=pc.Device.cpu)
    inspect(loose,"loose")
    mapping(loose,"loose",3)

try:
    main()
finally:
    unchanged=before==inputs()
    print("UNCHANGED",unchanged,"ELAPSED",time.perf_counter()-start)
    (out/"meta.json").write_text(json.dumps(dict(inputs=before,unchanged=unchanged,
        program_hash=digest(Path(__file__).read_bytes()),pycolmap=pc.__version__,
        command=sys.argv,elapsed=time.perf_counter()-start),indent=2),encoding="utf8")
