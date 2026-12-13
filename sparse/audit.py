"""Hold the original verified point pairs fixed, vary two triangulation options."""
import sys, argparse, csv
sys.dont_write_bytecode=True
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'vision'))
from run import NAMES,DEFAULT,inside,pc,np,SEED,csvout
p=argparse.ArgumentParser()
p.add_argument("--out",type=Path,default=root/"trial")
args=p.parse_args()
out=args.out.resolve()
assert out.is_relative_to(root)
track=[]
summary=[]
for label,allow,angle in [("relax",False,1.5),("two",True,.3),("angle_only",False,.3),("allow_only",True,1.5)]:
    path=out/label
    if label.endswith("_only"):
        path.mkdir(exist_ok=False)
        opt=pc.IncrementalPipelineOptions()
        opt.num_threads=1
        opt.random_seed=SEED
        opt.extract_colors=False
        opt.image_names=list(NAMES[3:])
        opt.min_model_size=2
        opt.min_num_matches=8
        opt.mapper.init_min_num_inliers=8
        opt.mapper.init_min_tri_angle=1.
        opt.mapper.abs_pose_min_num_inliers=8
        opt.mapper.filter_min_tri_angle=.3
        opt.triangulation.ignore_two_view_tracks=not allow
        opt.triangulation.min_angle=angle
        print(label,opt,flush=True)
        pc.incremental_mapping(out/"real.db",path,path,opt)
    m=pc.Reconstruction(path/"0") if (path/"0").exists() else None
    if m:
        for idx,pt in m.points3D.items():
            for e in pt.track.elements:
                im=m.image(e.image_id)
                i=NAMES.index(im.name)+1
                x,y=im.point2D(e.point2D_idx).xy
                roi=inside(i,[(x,y)])[0]
                corner=(i==5 and x>900 and y>1180) or (i==6 and x>800 and y>1120)
                track.append(dict(label=label,id3d=idx,image=i,x=x,y=y,roi=bool(roi),right_corner=bool(corner)))
    r=[z for z in track if z['label']==label]
    def count(k):
        return len({z["id3d"] for z in r if z[k]}-{z["id3d"] for z in r if not z[k]})
    summary.append(dict(label=label,allow_two=allow,min_angle=angle,registered=m.num_reg_images() if m else 0,
                        points=m.num_points3D() if m else 0,observations=len(r),all_roi=count("roi"),
                        all_right_corner=count("right_corner"),roi_obs=sum(z["roi"] for z in r),
                        mean_reprojection=m.compute_mean_reprojection_error() if m else None))
    print("SUMMARY",summary[-1],flush=True)
csvout(out/"factorial.csv",summary)
if track:csvout(out/"observations.csv",track)
