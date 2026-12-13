"""UV decal probes. Run with the sibling vision environment, no user media needed."""
from pathlib import Path
from datetime import datetime, timezone
import sys, hashlib, csv, time
import numpy as np
import cv2 as cv

root = Path(__file__).resolve().parent
out = root / 'out'
out.mkdir(exist_ok=True)
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
start = time.perf_counter()
print(datetime.now(timezone.utc).isoformat(), sys.version, "opencv", cv.__version__, "numpy", np.__version__)
print('single-thread CPU, 8-bit BGR, area filter. thresholds set before running')
encoders = {
    'png': ('.png', [cv.IMWRITE_PNG_COMPRESSION, 6]),
    'jpg95': ('.jpg', [cv.IMWRITE_JPEG_QUALITY, 95]),
    'jpg35': ('.jpg', [cv.IMWRITE_JPEG_QUALITY, 35]),
    'webp90': ('.webp', [cv.IMWRITE_WEBP_QUALITY, 90]),
    'webp35': ('.webp', [cv.IMWRITE_WEBP_QUALITY, 35]),
}
sizes = (512, 128, 64, 32)
limit = 36

def plate(design):
    y,x = np.indices((512,512))
    d = np.hypot(x-255.5, y-255.5) / 363
    bgr = np.round(np.stack([206-70*d, 229-72*d, 254-17*d],axis=-1)).astype('uint8')
    dark = (80, 44, 38)
    for cx in (184,327):
        if design != 'omit' or cx == 184:
            cv.circle(bgr, (cx,136), 4, dark, -1, lineType=cv.LINE_8)
    bgr[256:262,96:208] = dark
    bgr[256:262,304:416] = dark
    if design != 'symmetric':
        bgr[232:234,112:192] = dark
    bgr[320:392,96:416] = np.round(np.linspace([180,90,132],[119,171,235],320))
    return bgr

def resize(im,n):
    return cv.resize(im,(n,n), interpolation=cv.INTER_AREA)

def err(im,ref):
    return round(float(cv.absdiff(im,ref).mean()),6)

def probes(im):
    k = 512//len(im)
    y = cv.cvtColor(im,cv.COLOR_BGR2GRAY).astype('int16')
    def box(x0, y0, x1, y1):
        return y[y0//k:y1//k,x0//k:x1//k]
    def contrast(x):
        return round(float(box(x,96,x+32,112).mean()-box(x,128,x+32,160).min()),3)
    a, b = contrast(160), contrast(320)
    # Left-only extra stroke in a separate band, aligned with mirrored right-hand background.
    c = round(float((box(320,224,400,240)[:,::-1]-box(112,224,192,240)).mean(axis=1).max()),3)
    return a,b,c

master = plate('reference')
rows=[]
for design in ('reference','omit','symmetric'):
    src = plate(design)
    for codec,(suffix,options) in encoders.items():
        success, payload = cv.imencode(suffix, src, options)
        assert success
        dest = out / (design+'_'+codec+suffix)
        dest.write_bytes(payload.tobytes())
        decoded=cv.imdecode(np.frombuffer(dest.read_bytes(),dtype='uint8'), cv.IMREAD_COLOR)
        assert decoded.shape == master.shape
        for n in sizes:
            img = resize(decoded,n)
            a,b,c = probes(img)
            passed = min(a,b,c)>=limit
            r = dict(design=design,codec=codec,size=n,bytes=len(payload),
                     codec_mae=err(img,resize(src,n)), master_mae=err(img,resize(master,n)),
                     dot_l=a,dot_r=b,extra_line=c,all_visible=passed,
                     sha256=hashlib.sha256(payload.tobytes()).hexdigest())
            rows.append(r)
            print(design,codec,n,len(payload),r['codec_mae'],r['master_mae'],a,b,c,passed)
            if codec=='png' and n<512:
                assert cv.imwrite(str(out/(design+'_'+str(n)+'.png')),img)
with (root/'results.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
assert len(rows)==60
assert all(r['codec_mae']==0 for r in rows if r['codec']=='png')
assert next(r['all_visible'] for r in rows if r['design']=='reference' and r['codec']=='png' and r['size']==512)
assert not any(r['all_visible'] for r in rows if r['design']!='reference')
print('rows',len(rows), 'CSV SHA256', hashlib.sha256((root/'results.csv').read_bytes()).hexdigest(), 'seconds',round(time.perf_counter()-start,5))
