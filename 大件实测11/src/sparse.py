"""Read publisher's sparse NPY sensor results into losslessly indexed arrays. Keep full file CRC and SHA digests."""
from fetch import *
import numpy as np,io,struct
manifest={f['path']:f for f in json.loads((s/'manifest.json').read_text())['files']}
cfg=json.loads((r/'list.json').read_text('utf8'))
def valid(b,f):
 d=manifest[f];return len(b)==d['size'] and ('%08x'%zipfile.crc32(b))==d['crc32'].lower()
def convert(t):
 k,j=t;f=fn(k,j,'depth_npy');out=s/k/f'{j}.npz';out.parent.mkdir(exist_ok=True)
 if out.is_file():return True
 for trial in range(6):
  try:
   if (s/f).is_file():raw=(s/f).read_bytes()
   else:
    with ur.urlopen(ur.Request(url(f,trial),headers={'User-Agent':'figure-study/1.0'}),timeout=45) as stream:raw=stream.read()
   assert valid(raw,f)
   a=np.load(io.BytesIO(raw),allow_pickle=False);assert a.shape==(1155,1749) and np.isfinite(a).all()
   idx=np.flatnonzero(a).astype(np.int32);z=a.ravel()[idx]
   v=np.zeros_like(a);v.ravel()[idx]=z;assert np.array_equal(a,v)
   np.savez_compressed(out,idx=idx,z=z,shape=a.shape,sha=hashlib.sha256(raw).hexdigest())
   print(k,j,len(idx),flush=True);return True
  except Exception as e:print('retry',k,j,trial,repr(e)[:90],flush=True);time.sleep(.8+trial)
 return False
if __name__=='__main__':
 with cf.ThreadPoolExecutor(6) as pool:
  jobs=[(k,j) for phase in ['hold','fit'] for j in cfg['lucy'][phase] for k in cfg]
  assert all(list(pool.map(convert,jobs)))
