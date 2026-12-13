from pathlib import Path
import sys,urllib.request as u,concurrent.futures,time,json,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'.analysis'))
import onnxruntime as ort
path=root/'.sam';path.mkdir(exist_ok=True)
model='onnx-community/sam2.1-hiera-tiny-ONNX'
rev='b9034919d2d898944252ac8984061e0efa48ed21'
files=['vision_encoder.onnx','vision_encoder.onnx_data','prompt_encoder_mask_decoder.onnx','prompt_encoder_mask_decoder.onnx_data']
def info():
 cfg=json.load(u.urlopen('https://huggingface.co/api/models/'+model+'/tree/'+rev+'/onnx',timeout=20))
 data=[x for x in cfg if x['path'].split('/')[-1] in files]
 (path/'files.json').write_text(json.dumps(data,indent=2))
 def get(r):
  name=r['path'].split('/')[-1];target=path/name
  if target.exists() and target.stat().st_size==r['size']:return
  for trial in range(3):
   try:
    url=f"https://huggingface.co/{model}/resolve/{rev if trial!=1 else 'main'}/{r['path']}"
    with u.urlopen(url,timeout=72) as resp,target.with_suffix(target.suffix+'.part').open('wb') as f:
     h=hashlib.sha256()
     while b:=resp.read(1024*1024):h.update(b);f.write(b)
     assert f.tell()==r['size'] and ('lfs' not in r or h.hexdigest()==r['lfs']['oid'])
    target.with_suffix(target.suffix+'.part').replace(target)
    print('ok',name,target.stat().st_size,flush=True);return
   except Exception as ex:print('retry',name,ex,flush=True)
  raise RuntimeError(name)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(get,data))
def init():
 s=ort.SessionOptions();s.intra_op_num_threads=5;s.inter_op_num_threads=1;s.log_severity_level=3
 sessions=[]
 for name in files[::2]:
  a=ort.InferenceSession(str(path/name),sess_options=s,providers=['CPUExecutionProvider'])
  print(name,[(n.name,n.shape,n.type) for n in a.get_inputs()],[(n.name,n.shape,n.type) for n in a.get_outputs()],flush=True)
  sessions.append(a)
 return sessions
if __name__=='__main__':info();init()
