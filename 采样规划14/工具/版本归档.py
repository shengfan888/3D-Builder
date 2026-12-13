"""Reuse the verified history prefix, then build and verify revised archives independently."""
from pathlib import Path
import runpy,zipfile,shutil,sys,csv,os,json,hashlib
g=runpy.run_path(str(Path(__file__).with_name('归档.py')))
root=g['home'];old=g['dest'];dest=old/'移动版';dest.mkdir(exist_ok=True)
part=dest/'全量归档.zip.part'
def prepare():
 with g['catalog'].open(encoding='utf-8-sig') as f: names=[v[0] for v in list(csv.reader(f))[1:]]
 assert not part.exists()
 with zipfile.ZipFile(g['full']) as prev:
  items=prev.infolist();n=len(names)
  assert [k.filename for k in items[:n]]==names and items[n].filename=='00-先读.md'
  end=items[n].header_offset
  ver=root/'工具/前版交接原稿.zip'
  if not ver.exists():
   with zipfile.ZipFile(ver,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as d:
    for k in items[n:]:d.writestr(k.filename,prev.read(k))
    d.write(g['light'],g['light'].name)
    d.write(g['full'].with_suffix('.校验.json'),'原归档核验.json')
   with zipfile.ZipFile(ver) as check:assert not check.testzip()
  with part.open('xb') as fw,g['full'].open('rb') as read:
   rem=end
   while rem:
    b=read.read(min(rem,4*1024**2));assert b
    fw.write(b);rem-=len(b)
   # All preserved local file headers keep exactly the same byte offsets.
   with zipfile.ZipFile(fw,'w',allowZip64=True) as frozen:
    frozen.filelist=items[:n];frozen.NameToInfo={k.filename:k for k in items[:n]}
    assert frozen.start_dir==end
 with zipfile.ZipFile(part) as z:
  assert z.namelist()==names
  for k in [names[0],names[n//2],names[-1]]:z.read(k)
 print('history preserved',len(names),end,flush=True)
if sys.argv[1:]==['prepare']:prepare()
if sys.argv[1:]==['finish']:
 f=g['finish']
 f.__globals__.update(part=part,light=dest/'移动采样与开发计划-评审.zip',full=dest/'三维资产与移动采样-全量.zip')
 f()
