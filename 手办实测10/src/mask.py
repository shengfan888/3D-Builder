"""RGB-only SAM2 assistance, hand observed boxes, no pose or depth. Original photos are only read."""
from segment_model import init,root
import sys,os,json,time
import numpy as np,cv2 as cv
cv.setNumThreads(1)
enc,dec=init()
def extract(img,x,y,w,h,verbose=False):
 side=192; a=min(max(x-side//2,0),img.shape[1]-side);b=min(max(y-side//2,0),img.shape[0]-side)
 rgb=img[b:b+side,a:a+side,::-1]
 v=cv.resize(rgb,(1024,1024),interpolation=cv.INTER_LINEAR)
 v=(v.astype(np.float32)/255-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
 data=enc.run(None,{'pixel_values':v.transpose(2,0,1)[None].copy()})
 xx=x-a;yy=y-b
 inp={'image_embeddings.'+str(i):v for i,v in enumerate(data)}
 # A hand box with a single interior click.
 inp.update(input_points=np.array([[[[xx,yy]]]],np.float32)*(1024/side),input_labels=np.ones((1,1,1),np.int64),input_boxes=np.array([[[xx-w/2,yy-h/2,xx+w/2,yy+h/2]]],np.float32)*(1024/side))
 scores,p,logits=dec.run(None,inp)
 res=[]
 for score,mask in zip(scores[0,0],p[0,0]):
  m=(cv.resize(mask,(side,side),interpolation=cv.INTER_LINEAR)>0).astype(np.uint8)
  X,Y,W,H=cv.boundingRect(m)
  err=(abs(X-xx+w/2)+abs(Y-yy+h/2)+abs(X+W-xx-w/2)+abs(Y+H-yy-h/2))/(w+h)
  q=float(score)-.43*err
  res.append((q,float(score),int(m.sum()),m))
 pick=np.argmax([r[0] for r in res])
 full=np.zeros(img.shape[:2],np.uint8)
 full[b:b+side,a:a+side]=res[pick][3]*255
 return full,[int(pick),[r[:3] for r in res]]
for key in sys.argv[1:]:
 path=root/os.environ.get('MASK_ROLE','fit')/key
 files=list((path/'rgb').glob('*.png'))
 boxes=json.loads((path/'boxes.json').read_text())
 idx={p.name:json.loads((root/'source/test'/('00000'+{'ape':'1','cat':'6','duck':'9'}[key])/'index.json').read_text())[p.name][1] for p in files}
 out=path/'masks';out.mkdir(exist_ok=True)
 for file in sorted(files,key=lambda p:idx[p.name]):
  f=out/file.name
  if f.exists():continue
  st=time.time(); j=idx[file.name]; img=cv.imdecode(np.fromfile(file,np.uint8),cv.IMREAD_COLOR)
  m,q=extract(img,*boxes[j])
  cv.imencode('.png',m)[1].tofile(f)
  print(key,j,file.name,int((m>0).sum()),round(time.time()-st,3),q,flush=True)
