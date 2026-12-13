from pathlib import Path
from base64 import b64encode
import json,hashlib
HERE=Path(__file__).resolve().parent
RUN=HERE.parents[2]/'3D-Builder-Runs'/'jobs'/'figures-07'
DEST=HERE.parent/'交付'
e=HERE/'evidence'
metadata=json.loads((DEST/'核验/读回记录.json').read_text('utf8'))
def data(p,hash0=None):
    raw=p.read_bytes()
    if hash0:assert hashlib.sha256(raw).hexdigest()==hash0
    return 'data:image/'+('jpeg' if p.suffix=='.jpg' else 'png')+';base64,'+b64encode(raw).decode()
images={p.stem:data(p) for p in e.glob('*.png')}
for n,i in enumerate([7,6,4,5]):
    info=metadata['roundtrips'][n]
    images['p'+str(i)]=data(RUN/'refs'/f'{i}.jpg',info['photoDigest'])
    images['r'+str(i)]=data(next((DEST/'成图').glob(f'0{n+1}-*.png')),info['previewHash'])
out=HERE/'细节校对.html'
out.write_text((HERE/'review-template.html').read_text('utf8').replace('@@STATS@@',(e/'same-view.json').read_text('utf8')).replace('@@IMAGES@@',json.dumps(images,separators=(',',':'))),'utf8')
print(out,len(images),out.stat().st_size)
