from sparse import *
frames=[6,18,30,42,54,66]
if __name__=='__main__':
 assert all(not set(frames).intersection(o['fit']+o['hold']) for o in cfg.values())
 many([fn(k,j,a) for k in cfg for j in frames for a in ['rgb','masks_rgb']],6)
 with cf.ThreadPoolExecutor(4) as pool:assert all(list(pool.map(convert,[(k,j) for k in cfg for j in frames])))
 for k in cfg:
  for j in frames:
   for a in ['rgb','masks_rgb']:
    f=fn(k,j,a);assert valid((s/f).read_bytes(),f)
 (r/'extra.json').write_text(json.dumps(frames))
