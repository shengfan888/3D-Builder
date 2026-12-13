"""Check evidence, derive the two offline CSVs from the exact delivered data, and bundle the field kit."""
from pathlib import Path
import json, csv, hashlib, zipfile, base64, re
from statistics import mean
base=Path(__file__).resolve().parents[1];p=base.parent;d=base/'结果'
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as inf:
  for b in iter(lambda:inf.read(512*1024),b''): h.update(b)
 return h.hexdigest()
def rows(name):
 with (d/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
for x,deck in [(p/'大件实测11','第11轮.sha256'),(p/'production06','reports/SHA256SUMS.txt')]:
 entries=(x/deck).read_text(encoding='utf-8-sig').splitlines()
 for line in entries:
  h,f=line.split('  ',1);assert sha(x/f)==h,f
 print('verified',deck,len(entries))
photos=read(base/'cache/index.json')[:12]
for photo in photos[::3]:assert sha(Path(photo['path']))==photo['hash']
bench=read(d/'bench.json')
for m in bench['models']:assert sha(base/'models'/Path(m['rfilename']).name)==m['lfs']['sha256']
edges=rows('原片局部对照.csv');assert len(edges)==96
for mode in ('scale','jpeg'):
 for a in bench['order']:
  group=[o for o in edges if o['condition']==mode and o['method']==a]
  assert len(group)==12
  print(mode,a,round(mean(float(o['top10']) for o in group),5),round(mean(float(o['psnr']) for o in group),2))
pts=rows('跨视角匹配.csv');assert len(pts)==710
for a,test in zip(['source']+bench['order'],[1223,235,243,129,124]):
 group=[o for o in pts if o['method']==a and float(o['contrast'])==.012]
 assert len(group)==71 and sum(int(o['valid3']) for o in group)==test
ocr=read(d/'小字识别.json');assert len(ocr['rows'])==16
for a,n in ocr['scores'].items():assert sum(o[a].upper()=='BOSCH' for o in ocr['rows'])==n
assert sha(base/'models/english.onnx')==ocr['sha']
check=read(d/'手册检查.json');assert check['offline'] and not check['errors'] and not check['net'] and len(check['results'])==24
html=(d/'手机采样手册.html').read_text(encoding='utf8')
obj=json.JSONDecoder().raw_decode(html.split('const data=',1)[1])[0]
ref=base64.b64decode(html.split('src="data:image/jpeg;base64,')[1].split('"')[0])
assert hashlib.sha256(ref).hexdigest()==photos[9]['hash']
assert len(obj['types'])==len(rows('题材采样表.csv'))==12
kit=['手机采样手册.html','题材采样表.csv']
for tag,filename,l in [('small','手办补拍16张.csv',16),('large','单件扫描72张.csv',72)]:
 items=obj[tag];assert len(items)==l
 with (d/filename).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f)
  w.writerow(['机位','已拍','方位度','俯角度','主题','拍法','验收','建议文件名','实际文件名','补充说明'])
  for q in items:w.writerow([q[0],'否',q[1],q[2],q[6],q[3],q[4],q[5],'',''])
 assert len(rows(filename))==l
 kit.append(filename)
report=(d/'画质实测与采集建议.md').read_text('utf8')
for path in re.findall(r'\]\((.*?)\)',report):
 if not path.startswith('https://'):assert (d/path).is_file(),path
z=base/'手机采样包.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as bundle:
 for name in kit:bundle.write(d/name,name)
with zipfile.ZipFile(z) as bundle:
 assert not bundle.testzip() and len(bundle.filelist)==4
 for name in kit:assert bundle.read(name)==(d/name).read_bytes()
with (base/'第13轮.sha256').open('w',encoding='utf8') as f:
 for item in [*sorted(d.iterdir()),*sorted((base/'src').iterdir()),z,base/'score.log',base/'runtime/package.json']:
  if item.is_file():print(sha(item),'',item.relative_to(base).as_posix(),file=f)
print('PASS',z.name,z.stat().st_size)
