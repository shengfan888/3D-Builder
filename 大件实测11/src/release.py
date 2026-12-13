"""Packaging. No network, no production writes. Ensure records and readbacks agree with each deliverable."""
from score import *
import zipfile,hashlib,platform,scipy
rel=lambda p:p.relative_to(r).as_posix()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inventory():
 rows=[];allfiles=set()
 for k in cfg:
  group={**cfg[k]}
  if k in lf:group['bonus']=read(r/'extra.json')
  unique=[]
  for groupname,seq in group.items():
   unique+=seq
   for j in seq:
    if k in lf:
     rgb=s/fn(k,j);mask=s/fn(k,j,'masks_rgb');d=s/k/f'{j}.npz'
     with np.load(d) as a:rawsha=str(a['sha'])
     for f in [rgb,mask]:
      rec=manifest[f.relative_to(s).as_posix()]
      assert '%08x'%zipfile.crc32(f.read_bytes())==rec['crc32']
    else:
     rgb=lm/'rgb'/f'{j:06}.png';mask=lm/'mask_visib'/f'{j:06}_000000.png';d=lm/'depth'/f'{j:06}.png';rawsha=digest(d)
    allfiles.update([rgb,d])
    gt=groupname!='fit'
    if gt:
     allfiles.add(mask)
     assert digest(rgb)==digest(dest/'rgb'/f'{k}-{j:04}.png')
    rows.append([k,groupname,j,rel(rgb),digest(rgb),rel(d),digest(d),rawsha,rel(mask) if gt else '',digest(mask) if gt else ''])
  assert len(unique)==len(set(unique))
 assert len(rows)==126
 with (data/'采集清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['subject','split','frame','photo','rgb_sha256','depth_local','depth_local_sha256','source_depth_sha256','reference_mask','reference_mask_sha256']);w.writerows(rows)
 return allfiles
def archive(label,files):
 z=r/('第11轮-'+label+'.zip')
 paths=sorted(set(p for p in files if p.is_file()),key=rel)
 checks={rel(p):digest(p) for p in paths}
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as f:
  for p in paths:f.write(p,rel(p),compress_type=zipfile.ZIP_STORED if p.suffix in ('.png','.npz','.blend') else zipfile.ZIP_DEFLATED)
  f.writestr('SHA256-'+label+'.txt',''.join(h+'  '+p+'\n' for p,h in checks.items()))
 with zipfile.ZipFile(z) as f:
  assert f.testzip() is None
  assert len(f.namelist())==len(checks)+1
  for p,h in checks.items():
   with f.open(p) as v:assert hashlib.file_digest(v,'sha256').hexdigest()==h,p
 print('PASS',z.name,len(paths),round(z.stat().st_size/1048576,2),flush=True)
 return z
if __name__=='__main__':
 manifest={x['path']:x for x in read(s/'manifest.json')['files']}
 originals=inventory()
 assert 'PASS 234' in (s/'review.log').read_text('utf8')
 t=read(data/'viewer-test.json')
 assert t['views']==234 and t['min_iou']>.995 and t['max_channel_mae']<1 and not t['errors'] and not t['net']
 val=read(data/'glTF-check.json')
 assert len(val)==31 and not any(a['issues']['numErrors']+a['issues']['numWarnings'] for a in val)
 models=sorted((dest/'models').glob('*.glb'));assert len(models)==31
 assert len(list((dest/'blend').glob('*.blend')))==31 and len(list((dest/'rgb').glob('*.png')))==30
 rows=[]
 for f in models:
  key=f.stem;k,a=key.split('-');folder=r/('direct' if a=='S' else 'run1')/key
  report=read(folder/'report.json');seal=read(folder/'build-seal.json')
  assert seal['appcontainer'] and not report['nonmanifold']
  assert seal['input']['evidence.npz']==digest(r/'evidence'/k/(a+'.npz'))
  for ext,b in [('glb',f),('blend',dest/'blend'/(key+'.blend'))]:assert seal['outputs']['model.'+ext]==digest(b)
  workers=[p for p in (r/'src').rglob('produce.py') if digest(p)==seal['input']['produce.py']]
  assert len(workers)==1,(f,workers)
  rows.append([k,a,report['vertices'],report['faces'],report['nonmanifold'],report['blender'],report['time_s'],rel(workers[0]),seal['input']['produce.py'],seal['input']['evidence.npz'],seal['outputs']['model.glb'],seal['outputs']['model.blend']])
 with (data/'模型清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['subject','arm','vertices','faces','nonmanifold','blender','blender_build_s','worker','worker_sha256','input_sha256','glb_sha256','blend_sha256']);w.writerows(rows)
 print('env',platform.python_version(),np.__version__,cv.__version__,scipy.__version__,flush=True)
 if 'test' in sys.argv:sys.exit()
 notes=[r/'第11轮记录.md',dest/'第11轮实测报告.md']
 assert all(p.is_file() for p in notes)
 delivery=[t for t in dest.rglob('*') if 'views' not in t.parts]
 extras=[r/'list.json',r/'extra.json',s/'3dlf.json',s/'README.md',s/'manifest.json',s/'calib_pro/intrinsics/rgb_optic.json',r/'lm/source/dataset.json']
 for k in lf:extras.extend([s/'pro'/k/'pcd/poses_metric.json',s/'revopoint'/k/'fuse.ply'])
 for glob in ['src/**/*.py','src/*.mjs','src/*.html','src/*.js','src/*.css','lm/src/*.py','lm/source/test/000008/*.json','lm/fit/drill/*.json','lm/fit/drill/masks/*.png','work/*/turn-*.json','evidence/*/*.json','run1/*/*.json','alt/*/*.json','center/*/*.json','bonus/*/*.json','direct/*/*.json','center/*/observed.npz','bonus/*/observed.npz','direct/*/observed.npz','交付/data/*','交付/*.png','交付/views/*-axis.png','交付/views/*-scanner.png']:
  extras.extend(r.glob(glob))
 for log in 'fit ev build alt center cross fine guard bonus axis o o2 v direct internal review lm-solve'.split():
  a=s/(log+'.log')
  if a.exists() and b'http' not in a.read_bytes():extras.append(a)
 packages=[archive('成品',delivery+notes),archive('复核材料',list(originals)+extras+notes)]
 (r/'第11轮.sha256').write_text(''.join(digest(f)+'  '+rel(f)+'\n' for f in packages+notes+[dest/'打开大件对照.html',*sorted(dest.glob('*.png')),*sorted(data.glob('*'))]),encoding='utf8')
