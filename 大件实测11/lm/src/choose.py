"""Scheduler only. Select by capture geometry for equal view budget. Never pass GT labels or split angles to photo reconstruction."""
from fetch import *
import numpy as np
if __name__=='__main__':
 todo=[]
 for k in objects:
  path=dest/'test'/f'{k:06}'
  gt=json.loads((path/'scene_gt.json').read_text())
  info=json.loads((path/'scene_camera.json').read_text())
  # Selection uses capture metadata, not depth, test model, object reference geometry or masks.
  rows=[]
  for i,ts in gt.items():
   v=ts[0]
   assert v['obj_id']==k
   R=np.array(v['cam_R_m2c']).reshape(3,3);t=np.array(v['cam_t_m2c']);cam=-R.T@t
   d=np.linalg.norm(cam);unit=cam/d
   az=np.degrees(np.arctan2(*cam[:2][::-1]))%360
   el=np.degrees(np.arcsin(unit[2]))
   K=np.array(info[i]['cam_K']).reshape(3,3)
   u=K@t;u=u[:2]/u[2]
   if not (138<u[0]<502 and 122<u[1]<358):continue
   rows.append((int(i),az,el,d,*unit))
  a=np.array(rows)
  c=a[:,4:];hh=np.zeros(len(a),bool)
  pick=[]
  def take(role,angle,elev):
   rad=np.pi/180
   u=[np.cos(angle*rad)*np.cos(elev*rad),np.sin(angle*rad)*np.cos(elev*rad),np.sin(elev*rad)]
   diff=np.degrees(np.arccos(np.clip(c@u,-1,1)))
   prior=(np.maximum(0,a[:,3]-670)/28)**1.7
   penalty=np.zeros(len(a))
   if pick:
    sep=np.degrees(np.arccos(np.clip((c@c[pick].T).max(1),-1,1)))
    penalty=np.maximum(0,(14 if role=='hold' else 12)-sep)**2*6
   ii=(diff**2+prior+penalty+hh*1e9).argmin()
   pick.append(ii);hh[ii]=True
  for az in range(0,360,18):take('fit',az,19)
  for az in range(6,360,30):take('fit',az,52)
  for az in range(11,360,60):take('hold',az,35)
  out={role:[int(a[i,0]) for i in which] for role,which in [('fit',pick[:32]),('hold',pick[32:])]}
  (path/'split.json').write_text(json.dumps(out,indent=2))
  print(k,'chosen',np.round(a[pick,:4]).astype(int).T.tolist(),flush=True)
  def name(i,p):return f'test/{k:06}/{p}/{i:06}'+('_000000' if p=='mask_visib' else '')+'.png'
  todo.extend([name(i,'rgb') for i in out['fit']+out['hold']])
  todo.extend([name(i,'depth') for i in out['fit']+out['hold']])
  todo.extend([name(i,'mask_visib') for i in out['hold']])
 fetch(todo,8)
