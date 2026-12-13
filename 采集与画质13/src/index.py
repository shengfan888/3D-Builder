"""Index existing frozen RGB tensors (no generation). Group-specific acquisition matrices stay outside inference."""
import numpy as np,pathlib,json,hashlib
root=pathlib.Path(__file__).resolve().parents[1];project=root.parent
cache=root/'cache';cache.mkdir(exist_ok=True)
anchors=json.loads((project/'拍摄与转译09/实验/capture09-9ff1b888cf/profile.json').read_text('utf8'))['photos']
names=['ref-04.jpg','ref-05.jpg','ref-06.jpg','ref-07.jpg']
old=project/'private-input'
regions=[[(545,270,'hair'),(554,438,'ribbon'),(507,887,'boot')],[(548,360,'ear'),(697,701,'sleeve'),(354,925,'basket')],[(475,295,'eyes'),(627,894,'dome'),(582,1115,'shoe')],[(330,913,'blue'),(755,936,'grooves'),(516,453,'armor')]]
records=[]
for i,name in enumerate(names):
 f=old/name;h=hashlib.sha256(f.read_bytes()).hexdigest();assert anchors[str(i+4)]['sha256']==h
 for x,y,tag in regions[i]:records.append(dict(id=f'item{i+4}_{tag}',path=str(f),hash=h,x=x,y=y,size=288))
for k in ['lucy','dragon','drill']:
 p=project/'大件实测11/evidence'/k/('C.npz' if k=='drill' else 'W.npz')
 with np.load(p) as v:
  assert v['rgb'].shape==(32,408,408,3)
  for i,rgb in enumerate(v['rgb']):
   name=k+'_'+str(i);f=cache/(name+'.rgb');rgb.tofile(f)
   records.append(dict(id=name,frame=int(v['frames'][i]),path=str(f),hash=hashlib.sha256(f.read_bytes()).hexdigest(),size=408))
(cache/'index.json').write_text(json.dumps(records,ensure_ascii=False),'utf8')
(root/'结果'/'样本.json').write_text(json.dumps([{k:v for k,v in o.items() if k!='path'} for o in records],ensure_ascii=False,indent=1),'utf8')
print('matched original files',len(names),'test samples',len(records))
