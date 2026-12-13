"""Read selected LINEMOD frames from BOP's published ZIP by byte range, verifying each CRC."""
from pathlib import Path
import os,json,zipfile,urllib.request as req,struct,threading,io,concurrent.futures,time,hashlib,sys,random
here=Path(__file__).resolve().parent
root=here.parent
dest=root/'source'
dest.mkdir(exist_ok=True)
project='bop-benchmark/lm'
config=dest/'dataset.json'
if not config.exists():
 data=json.load(req.urlopen('https://huggingface.co/api/datasets/'+project,timeout=20));print(data,flush=True)
 config.write_text(json.dumps(data,indent=2),'utf8')
ver=json.loads(config.read_text())['sha']
archive='lm_test_all.zip'
hosts=['https://huggingface.co/datasets/'+project+'/resolve/'+branch+'/'+archive for branch in ('main',ver)]
def chunk(start,end,trial=0):
 for attempt in range(trial,trial+6):
  url=hosts[attempt%len(hosts)]+('' if attempt<2 else '?download=true&part='+str(start)+'x'+str(end)+'r'+str(attempt))
  try:
   with req.urlopen(req.Request(url,headers={'Range':'bytes='+str(start)+'-'+str(end),'Accept-Encoding':'identity','User-Agent':'figure-study/1.0'}),timeout=24) as r:
    h=r.getheader('Content-Range','');assert r.status==206 and h.startswith('bytes %s-%s/'%(start,end)),(r.status,h)
    b=r.read(end-start+1);assert len(b)==end+1-start
    return b
  except Exception as e:
   print('retry',attempt,start,end,str(e)[:145],flush=True);time.sleep(.6+attempt*.3)
 raise IOError((start,end))
size=10307252420
class IDX(io.RawIOBase):
 def __init__(self): self.pos=0;self.start=0;self.b=b''
 def seek(self,off,w=0):
  self.pos=off if w==0 else self.pos+off if w==1 else size+off
  return self.pos
 def tell(self):return self.pos
 def read(self,n=-1):
  p=self.pos;e=min(size,p+n if n>=0 else size)
  if e<=p: return b''
  if p<self.start or e>self.start+len(self.b):
   self.start=(size-65536 if p>size-65536 else p)
   fn=dest/('dir-%s-%s.dat'%(self.start,e))
   if not fn.exists():
    print('directory',self.start,e,flush=True)
    data=chunk(self.start,e-1);fn.write_bytes(data)
   self.b=fn.read_bytes()
  self.pos=e
  return self.b[p-self.start:e-self.start]
class Sub(IDX):
 def __init__(self,off,b):self.start=off;self.b=b;self.pos=0
 def read(self,n=-1):
  p=self.pos;self.pos+=n
  assert p>=self.start and n>=0 and self.pos<=self.start+len(self.b)
  return self.b[p-self.start:p-self.start+n]
def getindex():
 z=zipfile.ZipFile(IDX(),'r')
 return z
def get(z,name):
 f=dest/name
 k=z.getinfo(name)
 if f.exists() and zipfile.crc32(f.read_bytes())==k.CRC:return
 off=k.header_offset;end=off+30+len(name)+k.compress_size+100
 data=chunk(off,end)
 a,b=struct.unpack_from('<HH',data,26)
 assert data[:4]==b'PK\x03\x04' and data[30:30+a].decode()==name
 packed=data[30+a+b:30+a+b+k.compress_size]
 if k.compress_type==0:content=packed
 elif k.compress_type==8:
  import zlib
  content=zlib.decompress(packed,-15)
 else: raise ValueError(k.compress_type)
 assert len(content)==k.file_size and zipfile.crc32(content)==k.CRC
 f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(content)
 print(name,len(content),flush=True)
def fetch(names,threads=7):
 z=getindex(); failures=[]
 with concurrent.futures.ThreadPoolExecutor(threads) as ex:
  tasks={ex.submit(get,z,n):n for n in names}
  for t in concurrent.futures.as_completed(tasks):
   if t.exception():failures.append((tasks[t],repr(t.exception())))
 if failures: print('failures',failures);sys.exit(4)
objects=[8]
if __name__=='__main__':
 z=getindex();print(len(z.namelist()),z.namelist()[:5],z.namelist()[-5:],flush=True)
 names=[x for x in z.namelist() if x.count('/')==2 and any(x.startswith(f'test/{i:06}/') for i in objects) and x.endswith('.json')]
 print(names,flush=True)
 fetch([n for n in names if n.endswith(('scene_camera.json','scene_gt.json'))]+[f'test/{i:06}/rgb/000000.png' for i in objects])
