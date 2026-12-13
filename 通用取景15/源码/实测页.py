"""Shade a mesh from the numeric normals obtained by the isolated GLB ray test. No studio image is used as evidence."""
import numpy as np
from pathlib import Path
import hashlib,csv,base64,json,struct,zlib
D=Path(__file__).resolve().parent;H=D.parent;E=H/'验证'/'明细'
def png(a):
    h,w,c=a.shape;assert c==3
    def tag(code,b):
        return struct.pack('>I',len(b))+code+b+struct.pack('>I',zlib.crc32(code+b))
    data=b''.join(b'\0'+row.tobytes() for row in a.astype('uint8'))
    payload=b'\x89PNG\r\n\x1a\n'+tag(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+tag(b'IDAT',zlib.compress(data,7))+tag(b'IEND',b'')
    return 'data:image/png;base64,'+base64.b64encode(payload).decode()
def shader(d,n,zref,extent):
    n=n.copy();n[n[:,:,2]>0]*=-1
    visible=d>0
    y,x=np.mgrid[0:d.shape[0],0:d.shape[1]]
    # Consistent virtual key light and near-depth attenuation.
    key=np.clip(-n[:,:,0]*.441-n[:,:,1]*.625-n[:,:,2]*.64,0,1)
    base=.34+.61*key+.06*(n[:,:,2]+1.)
    base=base*np.clip(1.04+.15*(5.8-d),.62,1.)
    image=np.full(d.shape+(3,),[243,240,231],dtype='f')
    image[visible,:]=base[visible,None]*np.array([175,204,191])+np.array([24,12,12])
    err=image.copy();both=visible&(zref>0)
    frac=np.clip(abs(d-zref)/extent/.1,0,1)
    err[both]=np.array([183,218,203])+frac[both,None]*np.array([48,-142,-169])
    err[(~visible)&(zref>0)]=[82,76,158]
    err[visible&(zref==0)]=[35,99,167]
    return [png(a[35:445,115:525]) for a in (image,err)]
def group(k):
    source=E/('seat-v2' if k=='seat' else k)
    truth=np.load(source/'reference'/'frames.npz',allow_pickle=False)
    z,n,extent=truth['depth'],truth['normals'],float(truth['extent'])
    slots={'O':dict(img=[shader(v,w,v,extent)[:1] for v,w in zip(z,n)])}
    rows=[]
    mask=np.zeros(z.shape,np.uint8)
    for a in 'RSM':
        item=source/a;meta=json.loads((item/'mesh'/'report.json').read_text())
        rr=json.loads((item/'reopen'/'verify.json').read_text())
        assert rr['faces']==meta['faces'] and meta['nonmanifold']==0
        for directory in [item/'reopen',item/'mesh',source/'reference']:
            cert=json.loads((directory/'seal.json').read_text())
            assert cert['appcontainer'] and all(hashlib.sha256((directory/key).read_bytes()).hexdigest()==val for key,val in cert['outputs'].items())
        reopened=json.loads((item/'reopen'/'seal.json').read_text())
        assert reopened['inputs']['model.glb']==hashlib.sha256((item/'mesh'/'model.glb').read_bytes()).hexdigest()
        dat=np.load(item/'reopen'/'observed.npz');depth=dat['depth'];normals=dat['normals']
        rendered=[];samples=[]
        for i,(v,w,y) in enumerate(zip(depth,normals,z)):
            fg=(v>0)|(y>0)
            m=(v>0)&(y>0);mask[i]|=fg
            iou=100*float(m.sum())/fg.sum()
            mae=100*float(np.abs(v[m].astype('f8')-y[m]).mean())/extent
            row=next(j for j in results if j['target']==k and j['arm']==a and int(j['view'])==i)
            assert abs(iou-float(row['IoU']))<.0001 and abs(mae-float(row['depthMAE']))<.0001
            rendered.append(shader(v,w,y,extent));samples.append([float(iou),float(mae)])
        for name,part in [('六视角',samples),('高位两视角',samples[-2:])]:
            vals=np.mean(part,axis=0)
            rows.append(dict(物体=k,组合=a,视角=name,轮廓交并比百分数=round(float(vals[0]),5),深度误差占最大边百分数=round(float(vals[1]),5),三角面=rr['faces']))
        slots[a]=dict(img=rendered,sample=samples,mean=np.mean(samples,axis=0).tolist(),high=np.mean(samples[-2:],axis=0).tolist())
    assert mask[:,35:445,115:525].sum()==mask.sum()
    return slots,rows
results=list(csv.DictReader((E/'留出视角.csv').open(encoding='utf-8-sig')))
db={};rows=[]
for key in ('seat','arch'):
    slots,r=group(key);db[key]=slots;rows+=r
with (H/'验证'/'模型指标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
db['angles']=[[j['az'],j['el']] for j in results[:6]]
page=(D/'实测模板.html').read_text('utf8').replace('/*TOKENS*/',(D/'取景.tokens.css').read_text(encoding='utf8')).replace('/*VALUES*/',json.dumps(db,separators=(',',':')))
(H/'看重建对照.html').write_text(page,encoding='utf8')
print('6 glb, 36 pairs checked. page bytes',len(page.encode()))

