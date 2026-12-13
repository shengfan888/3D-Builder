from pathlib import Path
import zipfile,json,csv,hashlib,shutil,sys,subprocess
root=Path(__file__).resolve().parents[1];out=root/'交付'
read=lambda p:json.loads(p.read_text('utf8'))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def manifest():
 rows=[]
 for k,id in [('cat',6),('duck',9),('ape',1)]:
  p=root/'source/test'/f'{id:06}'
  gt,cam,split,extra=[read(p/(key+'.json')) for key in ['scene_gt','scene_camera','split','extra']]
  assert len(set(split['fit']+split['hold']+extra))==44
  for role,frames in {**split,'extra':extra}.items():
   for order,n in enumerate(frames,1):
    c=cam[str(n)];v=gt[str(n)][0]
    assert v['obj_id']==id
    f=p/f'rgb/{n:06}.png';d=p/f'depth/{n:06}.png'
    mask='' if role=='fit' else (p/f'mask_visib/{n:06}_000000.png').relative_to(root).as_posix()
    rows.append([k,id,role,order,n,f.relative_to(root).as_posix(),d.relative_to(root).as_posix(),mask,c['depth_scale'],*c['cam_K'],*v['cam_R_m2c'],*v['cam_t_m2c'],sha(f),sha(d)])
 with (root/'采集清单.csv').open('w',newline='',encoding='utf-8-sig') as s:
  w=csv.writer(s);w.writerow(['object','id','split','order','frame','rgb','depth','mask_visib','depth_scale']+[f'{t}{i}{j}' for t in 'KR' for i in range(3) for j in range(3)]+['tx_mm','ty_mm','tz_mm','rgb_sha256','depth_sha256']);w.writerows(rows)
 assert len(rows)==132
 return rows
def savezip(file,lookup):
 assert not any('..' in Path(s).parts or Path(s).is_absolute() for s in lookup)
 digests=[]
 with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for n,p in sorted(lookup.items()):
   digests.append(sha(p)+'  '+n)
   z.write(p,n,compress_type=zipfile.ZIP_STORED if p.suffix.lower() in ['.png','.blend'] else zipfile.ZIP_DEFLATED)
  z.writestr('SHA256SUMS.txt','\n'.join(digests)+'\n')
 with zipfile.ZipFile(file) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(set(z.namelist()))==len(lookup)+1
 print(file.name,round(file.stat().st_size/2**20,2),'MiB',len(digests),'files',sha(file),flush=True)
def public():
 assert len(list((out/'models').glob('*.glb')))==len(list((out/'source_blend').glob('*.blend')))==15
 assert len(list((out/'rgb').glob('*.png')))==36
 a=read(out/'data/viewer-test.json');assert not a['errors'] and a['min_iou']>.995 and a['views']==126
 refs={f.relative_to(out).as_posix():f for f in out.rglob('*') if f.is_file() and f.parent.name!='views'}
 savezip(root/'手办实拍对照-成品.zip',refs)
def evidence():
 rows=manifest()
 l={}
 def add(p):l[p.relative_to(root).as_posix()]=p
 for r in rows:
  for file in r[5:8]:
   if file:add(root/file)
 for q in ['复核说明.md','采集清单.csv','source/dataset.json','source/build.log','source/build2.log','source/verify2.log','source/extra-run.log','source/mask.log','source/holdmask.log','source/fetch.log','source/extra.log']:add(root/q)
 for glob in ['source/test/*/*.json','src/*.py','src/*.mjs','src/*.js','src/*.html','evidence/*/*','fit/*/*.json','hold/*/*.json','fit/*/masks/*.png','hold/*/masks/*.png','fit/*/colmap*/solution.json','r1/*/*.json','r1/inputs/*/A.npz','r1/inputs/*/*.json','r2/*/*','s3/*/*','s3base/*/*','交付/data/*']:
  for p in root.glob(glob):
   if p.is_file():add(p)
 for file in ['results.json','extra.json','per_view.csv','extra.csv','audit.json','eye.json']:l['对照/'+file]=out/'data'/file
 savezip(root/'手办实拍对照-复核材料.zip',l)
def test():
 import tempfile
 with tempfile.TemporaryDirectory(dir=root/'inspect',prefix='check_') as tmp:
  d=Path(tmp)
  with zipfile.ZipFile(root/'手办实拍对照-复核材料.zip') as z:
   for n in z.namelist():
    assert not Path(n).is_absolute() and '..' not in Path(n).parts
   z.extractall(d)
  for line in (d/'SHA256SUMS.txt').read_text('utf8').splitlines():
   h,n=line.split('  ',1);assert h==sha(d/n)
  for n in ['score','extra_score','audit','details']:
   proc=subprocess.run([sys.executable,'-B',str(d/'src'/(n+'.py'))],capture_output=True,cwd=d,timeout=160)
   if proc.returncode:raise Exception(proc.stderr.decode('utf8','replace')[-750:])
   print(n,'replayed',flush=True)
  for p in (d/'对照').glob('*'):
   assert sha(p)==sha(d/'交付/data'/p.name),p.name
  print('All 6 files match the original results byte for byte',flush=True)
if __name__=='__main__':
 if 'public' in sys.argv:public()
 if 'evidence' in sys.argv:evidence()
 if 'test' in sys.argv:test()
