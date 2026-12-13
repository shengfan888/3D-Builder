"""Illustrative held-out eye detail. Fixed native image windows chosen on the real photos."""
from score import out,read,load,cv,json,np
import csv
def slope(rgb,y,x):
 gray=rgb[:,:,:3].astype('f')@[.0722,.7152,.2126]
 grad=np.hypot(cv.Sobel(gray,-1,1,0,ksize=3),cv.Sobel(gray,-1,0,1,ksize=3))/8.
 return float(np.percentile(grad[y-6:y+7,x-6:x+7],95))
def go():
 data=read(out/'data/results.json');detail=[]
 for item,crop in zip(data['items'],[(373,175),(309,104)]):
  f=item['shots'][0];x,y=crop
  d=dict(k=item['k'],id=f['id'],tag=f['tag'],x=x,y=y,side=13,stats={})
  for a in ['ref','A','K','B','C']:
   image=load(out/'rgb'/(f['tag']+'.png')) if a=='ref' else load(out/'views'/(f['tag']+'-'+a+'.png'))
   if a!='ref':assert image[y-7:y+8,x-7:x+8,3].min()==255
   d['stats'][a]=slope(image,y,x)
  detail.append(d)
 (out/'data/eye.json').write_text(json.dumps(detail,indent=1))
 print(detail)
if __name__=='__main__':go()
