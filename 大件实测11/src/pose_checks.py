from evidence import *
if __name__=='__main__':
 allscores={}
 for k in lf:
  ids=cfg[k]['fit']
  for j in ids:
   if not (r/'work'/k/f'{j}.npz').exists():prepare(k,j)
  vals={}
  for a in [0,1,-1,'R']:
   R,t=rig(k,a,ids)[:2] if a=='R' else official(k,ids,a)
   vals[str(a)]=project(k,R,t,K)
  print(k,vals,flush=True);allscores[k]=vals
 (r/'交付/data/pose-check.json').write_text(json.dumps(allscores,indent=1))
