"""Documentary snapshot. The two historical input trees are read only. Python 3.13."""
from pathlib import Path
import os, sys, json, time, shutil, hashlib, collections, stat, csv, zipfile
home=Path(__file__).resolve().parents[1]; main=home.parent; runs=main.parent/'3D-Builder-Runs'
dest=home/'交付';work=home/'工作';idx=home/'01-现状';personal=home/'06-原始资料'
for q in (dest,work,idx,personal):q.mkdir(parents=True,exist_ok=True)
part=dest/'全量归档.zip.part'
full=dest/'三维资产与采样规划14-全量.zip'
light=dest/'采样规划14-评审包.zip'
catalog=idx/'历史文件清单.csv'
docroot='3D-Builder/采样规划14/'
def walk(base,name,skip=()):
 def fail(error): raise error
 for root,ds,fs in os.walk(base,topdown=True,onerror=fail):
  path=Path(root)
  if path==base:ds[:]=[k for k in ds if k not in skip]
  ds.sort();fs.sort()
  for leaf in ds+fs:
   p=path/leaf;s=p.lstat()
   if getattr(s,'st_file_attributes',0)&1024 or p.is_symlink():raise RuntimeError(str(p))
   assert stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode)
   yield p, name+'/'+p.relative_to(base).as_posix()+('/' if stat.S_ISDIR(s.st_mode) else ''),s
def history():
 yield from walk(main,'3D-Builder',(home.name,'.git','private-input'))
 yield from walk(runs,'3D-Builder-Runs')
 yield from walk(personal,docroot.rstrip('/')+'/06-原始资料')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy_inputs():
 src=Path(main/'private-input')
 files=[src/k for k in ['ref-04.jpg','ref-05.jpg','ref-06.jpg','ref-07.jpg','ref-01.png','ref-02.png','ref-03.png']]
 files += [Path(main/'private-input/agent_3d_quality_report_zh.md'),Path(main/'private-input/agent_3d_oss_research_report_zh.md'),Path(main/'private-input/已粘贴的文本.txt')]
 for p in files:
  assert p.is_file()
  to=personal/p.name
  if not to.exists():shutil.copy2(p,to)
  assert digest(to)==digest(p)
def put(z,p,name,s):
 info=zipfile.ZipInfo.from_file(p,name,strict_timestamps=False)
 if name.endswith('/'):
  z.writestr(info,b'');return ''
 info.compress_type=zipfile.ZIP_STORED if p.suffix.lower() in ('.zip','.jpg','.jpeg','.webp','.png','.mp4','.gif','.whl','.xz','.gz','.7z','.woff2','.zst','.heic') else zipfile.ZIP_DEFLATED
 info.compress_level=1
 h=hashlib.sha256()
 with p.open('rb') as f,z.open(info,'w',force_zip64=s.st_size>1900000000) as dst:
  while b:=f.read(1024*1024):h.update(b);dst.write(b)
 a=p.stat()
 if (s.st_size,s.st_mtime_ns)!=(a.st_size,a.st_mtime_ns) or info.file_size!=s.st_size:raise RuntimeError(str(p))
 return h.hexdigest()
def start():
 assert not full.exists() and not part.exists()
 copy_inputs()
 count=0;size=0;time0=time.time();group=collections.defaultdict(lambda:[0,0,0])
 with zipfile.ZipFile(part,'x',allowZip64=True) as z, catalog.open('x',encoding='utf-8-sig',newline='') as o:
  w=csv.writer(o);w.writerow(['归档相对路径','类型','字节','原修改时间_ns','SHA256'])
  for p,name,s in history():
   sha=put(z,p,name,s)
   n=s.st_size if sha else 0
   w.writerow([name,'file' if sha else 'dir',n,s.st_mtime_ns,sha])
   if sha:count+=1;size+=n
   k=name.split('/');k='/'.join(k[:2]) if len(k)>2 else k[0]+'/(根目录文件)'
   a=group[k];a[0]+=int(bool(sha));a[1]+=n;a[2]+=int(not sha)
   if time.time()-time0>12:print('history',count,size,name[:62],flush=True);time0=time.time();o.flush()
 print('history closed',count,size,part.stat().st_size,flush=True)
 (idx/'目录统计.json').write_text(json.dumps(group,ensure_ascii=False,indent=2),'utf8')
def validate(zpath,manifest):
 with zipfile.ZipFile(zpath) as z:
  entries=z.infolist();assert len(entries)==len(manifest)==len(set(o.filename.casefold() for o in entries))
  n=0;total=0;time0=time.time()
  for info in entries:
   name=info.filename;assert not name.startswith('/') and '..' not in name.split('/') and ':' not in name
   expected=manifest[name]
   with z.open(info) as f:
    actual=hashlib.file_digest(f,'sha256').hexdigest()
   if info.is_dir():assert info.file_size==0;continue
   assert actual==expected,(name,actual,expected)
   n+=1;total+=info.file_size
   if time.time()-time0>20:print('rechecked',n,total,flush=True);time0=time.time()
 return dict(files=n,dirs=len(entries)-n,uncompressed=total,archive=zpath.stat().st_size,sha256=digest(zpath),crc_failures=0,sha256_failures=0)
def finish():
 assert part.exists() and not full.exists() and not light.exists()
 with catalog.open(encoding='utf-8-sig') as o:rows=list(csv.reader(o))[1:]
 check={n:(int(sz),int(t),h) for n,k,sz,t,h in rows}
 seen=set()
 for p,n,s in history():
  x=check[n];seen.add(n)
  if x[2]:assert x[:2]==(s.st_size,s.st_mtime_ns),n
 assert seen==set(check)
 manifest={n:h for n,(sz,t,h) in check.items()};mini={}
 rootpage=home/'工具'/'归档入口.md'
 with zipfile.ZipFile(part,'a',allowZip64=True) as z,zipfile.ZipFile(light,'x',allowZip64=True) as b:
  assert set(z.namelist())==set(manifest)
  manifest['00-先读.md']=put(z,rootpage,'00-先读.md',rootpage.stat())
  for p,n,s in walk(home,docroot.rstrip('/'),('工作','交付','06-原始资料')):
   assert n not in manifest;manifest[n]=put(z,p,n,s)
   rel=n[len(docroot):]
   if rel in ('01-现状/历史文件清单.csv',) or rel.startswith('工具/'):continue
   mini[rel]=put(b,p,rel,s)
 print('committed',len(manifest),len(mini),flush=True)
 for path,expected in [(light,mini),(part,manifest)]:
  result=validate(path,expected)
  if path==part:part.rename(full);path=full
  result['archive_file']=path.name
  path.with_suffix('.sha256').write_text(result['sha256']+'  '+path.name+'\n','utf8')
  path.with_suffix('.校验.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),'utf8');print(result,flush=True)
if __name__=='__main__':
 if sys.argv[1:]==['history']:start()
 elif sys.argv[1:]==['finish']:finish()
 else:print('history then finish on original workstation only')
