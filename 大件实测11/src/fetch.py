from pathlib import Path
import os,sys,json,concurrent.futures as cf,urllib.request as ur,hashlib,time,zipfile,random,threading
r=Path(__file__).resolve().parents[1];s=r/'source'
repo='cstr/3dlf-scan'
api='https://huggingface.co/api/datasets/'+repo;file=s/'3dlf.json'
if not file.exists():file.write_bytes(ur.urlopen(api,timeout=35).read())
data=json.loads(file.read_text('utf8'));revision=data['sha']
files={q['rfilename'] for q in data['siblings']}
subjects=['armadillo','asian_dragon','bunny','dragon','happy','lucy','thai_statue']
def url(f,trial=0):
 return 'https://huggingface.co/datasets/'+repo+'/resolve/'+('main' if trial%2==0 else revision)+'/'+f+('' if trial<2 else '?download=true')
def get(f):
 assert f in files,f
 p=s/f
 if p.is_file() and p.stat().st_size>0:return p
 p.parent.mkdir(exist_ok=True,parents=True)
 for trial in range(5):
  try:
   with ur.urlopen(ur.Request(url(f,trial),headers={'User-Agent':'public-object-study/1.0'}),timeout=24+9*trial) as a:
    raw=a.read()
    if a.getheader('Content-Length'):assert int(a.getheader('Content-Length'))==len(raw)
    assert len(raw)>32 and not raw.startswith(b'<!DOCTYPE') and (not f.endswith('png') or raw[:4]==b'\x89PNG')
    p.write_bytes(raw);print('ok',f,len(raw),flush=True);return p
  except Exception as e:print('retry',trial,f,str(e)[:70],flush=True);time.sleep(.4*(trial+1))
 raise IOError(f)
def many(todo,n=9):
 bad=[]
 with cf.ThreadPoolExecutor(n) as pool:
  futures={pool.submit(get,f):f for f in dict.fromkeys(todo)}
  for job in cf.as_completed(futures):
   if job.exception():bad.append(futures[job])
 if bad:raise Exception(bad[:10])
def fn(k,j,d='rgb',cam='pro'):
 if d=='pcd':return f'{cam}/{k}/pcd/{k}_{j}_pcd.ply'
 suf={'rgb':'rgb.png','rgb_bright':'rgb.png','depth':'depth.png','depth_sparse':'depthSparse.png','depth_hifi':'depth_hifi.npy','depth_npy':'depth.npy','masks_rgb':'mask_rgb.png','masks_depth':'mask.png'}[d]
 return f'{cam}/{k}/{d}/{k}_{j}_{suf}'
if __name__=='__main__':
 if 'pilot' in sys.argv:many(['manifest.json','README.md','calib_pro/intrinsics/rgb_optic.json']+[f'pro/{k}/pcd/poses_metric.json' for k in subjects]+[fn(k,0,d) for k in subjects for d in ('rgb','masks_rgb','depth_sparse','depth')]+[fn('dragon',0,d) for d in ['depth_npy','depth_hifi','rgb_bright']])
 if 'run' in sys.argv:
  cfg=json.loads((r/'list.json').read_text('utf8'))
  todo=[fn(k,j,d) for d in sys.argv[2:] for k,o in cfg.items() for j in o['fit']+o['hold']]
  many(todo,10)
