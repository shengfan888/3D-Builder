"""Photo-only pose reconstruction based on sparse/test_sfm.py. Scheduler stages 32 RGB files, no depth, masks, or object poses."""
import os,time,json,sys
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np,pycolmap as pc
seed=4172
def solve(path,cal=False):
 st=time.time();out=path/('colmap_cal' if cal else 'colmap');out.mkdir(exist_ok=True)
 folder=path/'rgb'
 names=sorted([x.name for x in folder.glob('*.png')]);assert len(names)==32
 db=out/'sfm.db';reader=pc.ImageReaderOptions()
 reader.camera_model='PINHOLE' if cal else 'SIMPLE_PINHOLE'
 if cal:reader.camera_params='572.4114,573.57043,325.2611,242.04899'
 opt=pc.FeatureExtractionOptions();opt.num_threads=4
 opt.sift.max_num_features=3600
 if not db.exists():
  pc.extract_features(db,folder,image_names=names,camera_mode=pc.CameraMode.SINGLE,reader_options=reader,extraction_options=opt,device=pc.Device.cpu)
  mo=pc.FeatureMatchingOptions();mo.num_threads=5
  tv=pc.TwoViewGeometryOptions();tv.ransac.random_seed=seed;tv.ransac.num_threads=1
  pc.match_exhaustive(db,matching_options=mo,verification_options=tv,device=pc.Device.cpu)
 cfg=pc.IncrementalPipelineOptions();cfg.num_threads=4;cfg.random_seed=seed;cfg.extract_colors=False;cfg.image_names=names
 cfg.min_model_size=4
 cfg.ba_refine_focal_length=not cal;cfg.ba_refine_extra_params=False
 models=pc.incremental_mapping(db,folder,out,cfg)
 facts={'observations':len(names),'version':pc.__version__,'calibrated':cal,'models':[]}
 for mid,m in models.items():
  cams={}
  for iid in m.reg_image_ids():
   im=m.image(iid);ext=im.cam_from_world().matrix()
   K=im.camera.calibration_matrix()
   # COLMAP pixel center is (0.5,0.5). Output uses OpenCV pixel indexing.
   K[:2,2]-=.5
   cams[im.name]=dict(K=K.tolist(),R=ext[:3,:3].tolist(),t=ext[:,3].tolist())
  facts['models'].append(dict(id=mid,n=len(cams),error=m.compute_mean_reprojection_error(),points=m.num_points3D(),views=cams))
 facts['models'].sort(key=lambda r:-r['n']);facts['duration']=time.time()-st
 (out/'solution.json').write_text(json.dumps(facts,indent=2))
 print('RESULT',path,[(r['n'],r['points'],r['error'],list(r['views'].values())[0]['K'][0]) for r in facts['models']],round(facts['duration'],2),flush=True)
if __name__=='__main__':
 for k in sys.argv[1:]:solve(Path(__file__).resolve().parents[1]/'fit'/k,os.environ.get('CALIBRATE')=='yes')
