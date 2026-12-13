"""Fetch two named public ONNX files only. Pin repo revision and validate SHA-256 from HF LFS."""
import urllib.request as u, json,hashlib,concurrent.futures as cf
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'models'
src='thisismert/real-esrgan-onnx'
rev='238b42ef61dcf2cd2c8b3632208ae29b847f194d'
def fetch(url):
 for i in range(3):
  try:return u.urlopen(u.Request(url,headers={'User-Agent':'model-capture-audit/1.0'}),timeout=25).read()
  except Exception as e:
   if i==2:raise
   print('retry',str(e)[:70],flush=True)
def get(name):
 b=next(t for t in info['siblings'] if t['rfilename']=='onnx/'+name)
 file=p/name
 url=f'https://huggingface.co/{src}/resolve/{rev}/onnx/{name}'
 s=file.read_bytes() if file.is_file() else fetch(url)
 assert len(s)==b['size'] and hashlib.sha256(s).hexdigest()==b['lfs']['sha256']
 file.write_bytes(s)
 print(name,len(s),b['lfs']['sha256'],flush=True)
 return {**b,'url':url}
info=json.loads(fetch('https://huggingface.co/api/models/'+src+'?blobs=true'));assert info['sha']==rev
with cf.ThreadPoolExecutor(2) as pool:meta=list(pool.map(get,['realesr-general-x4v3.onnx','realesr-general-wdn-x4v3.onnx']))
(p/'info.json').write_text(json.dumps(meta,indent=1))
