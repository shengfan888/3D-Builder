from pathlib import Path
import numpy as np,sys,json,cv2 as cv
r=Path(__file__).resolve().parents[1];prev=r.parent/'手办实测10'
sys.path.insert(0,str(prev/'src'))
from segment_model import init
enc,dec=init()
code=(prev/'src/mask.py').read_text()
exec(('def extract'+code.split('def extract')[1].split('for key in sys.argv')[0]).replace('side=192','side=320').replace('[[[[xx,yy]]]]','[[[[xx,yy-h*.19]]]]'))
path=r/'lm/fit/drill';out=path/'masks';out.mkdir(exist_ok=True)
ids=json.loads((r/'lm/source/test/000008/split.json').read_text())['fit']
boxes=json.loads((path/'boxes.json').read_text())
for i,(j,box) in enumerate(zip(ids,boxes)):
 name=f'{j:06}.png'
 if (out/name).exists() and str(i) not in sys.argv:continue
 img=cv.imdecode(np.fromfile(path/'rgb'/name,np.uint8),1)
 m,q=extract(img,*box)
 cv.imencode('.png',m)[1].tofile(out/name)
 print(i,j,box,cv.boundingRect(m),int((m>0).sum()),flush=True)
