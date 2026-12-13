"""Factorial remedy study. Import the same thresholds and rendering probes."""
from test import *

def save(name, rows):
    with (root/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(name,len(rows),hashlib.sha256((root/name).read_bytes()).hexdigest())
    for n, style in sorted(set((r['start_width'],r['style']) for r in rows)):
        block = [r for r in rows if r['start_width']==n and r['style']==style]
        print(n, style, 'visible',sum(r['all_visible'] for r in block),'/',len(block),
              'minimum contrast dots/line',min(min(r['dot_l'],r['dot_r']) for r in block), min(r['extra_line'] for r in block))

def assess(image, start_width, style, dx, dy):
    a,b,c=probes(image)
    return dict(start_width=start_width,style=style,width=len(image),dx=dx,dy=dy,
                dot_l=a,dot_r=b,extra_line=c,all_visible=min(a,b,c)>=limit)

if __name__=='__main__':
    fixes=[]
    for style in ('reference','line6','line6dot7','zoom128'):
        target=master.copy()
        if style.startswith('line6'):
            target[230:236,112:192]=(80,44,38)
        if style=='line6dot7':
            for cx in (184,327):
                cv.circle(target,(cx,136),7,(80,44,38),-1,lineType=cv.LINE_8)
        if style.startswith('line6'):
            assert cv.imwrite(str(out/(style+'.png')),target,[cv.IMWRITE_PNG_COMPRESSION,6])
        p=np.pad(target,((4,4),(4,4),(0,0)),mode='edge')
        for dx in range(-4,4):
            for dy in range(-4,4):
                shifted=np.concatenate((p[4-dy:516-dy,4-dx:260-dx],p[4-dy:516-dy,260+dx:516+dx]),axis=1)
                for n in (32,64):
                    rendered=resize(shifted,128 if style=='zoom128' else n)
                    fixes.append(assess(rendered,n,style,dx,dy))
    save('fix.csv',fixes)
    assert len(fixes)==512
    if not (root/'webgl.json.gz').exists():
        sys.exit()
    import json, gzip
    rendered=json.loads(gzip.decompress((root/'webgl.json.gz').read_bytes()))
    readback=[]
    for r in rendered['data']:
        # Coordinates in readPixels have been mapped to match source PNG (y=0 at top).
        img=np.array(r['rgb'],dtype='uint8').reshape((r['width'],r['width'],3))[:,:,::-1]
        readback.append(assess(img,r['width'],r['style'],r['dx'],r['dy']))
    save('webgl.csv',readback)
