"""A six-face UV seam fixture. No input images. CPU sampler on embedded PNG and GLB buffers."""
from pathlib import Path
import csv, io, json, struct, sys
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root/'.deps'),str(root.parents[1]/'geometry/.deps')]
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import trimesh as tm
import xatlas

out = Path(sys.argv[1]).resolve()
explore = '--explore' in sys.argv
out.mkdir(parents=True,exist_ok=True)
box = tm.creation.box(extents=[.06,.04,.03])
src,tri = np.asarray(box.vertices),np.asarray(box.faces)
normals = np.round(box.face_normals).astype(int)
axis = np.argmax(abs(normals),axis=1)
labels = axis*2 + (normals[np.arange(len(tri)),axis]>0)
colors = np.array([[230,30,50],[40,240,30],[20,40,245],[250,215,50],[220,60,230],[40,215,220]],np.uint8)
rows = []

def bake(uv,faces,h,w,dilate):
    # Axis-aligned rectangular charts are verified for this box only.
    im = np.zeros((h,w,3),np.uint8)
    for key,color in enumerate(colors):
        pts = uv[np.unique(faces[labels==key])]*[w,h]-.5
        assert len(pts)==4 and all(len(np.unique(x.round(3)))==2 for x in pts.T)
        lo,hi = np.rint(pts.min(0)).astype(int),np.rint(pts.max(0)).astype(int)
        assert not im[lo[1]:hi[1]+1,lo[0]:hi[0]+1].any()
        im[lo[1]:hi[1]+1,lo[0]:hi[0]+1] = color
    if dilate:
        dist,idx = distance_transform_edt(~im.any(axis=2),return_indices=True)
        mask = dist<=dilate
        im[mask] = im[tuple(idx[:,mask])]
    return Image.fromarray(im)

def export(path,verts,faces,uv,im):
    # trimesh uses lower-left V. Projected coordinates above are upper-left image rows.
    visual = tm.visual.TextureVisuals(uv=uv*[1,-1]+[0,1],
                material=tm.visual.material.PBRMaterial(baseColorTexture=im,metallicFactor=0.0))
    obj = tm.Trimesh(vertices=verts,faces=faces,visual=visual,process=False)
    path.write_bytes(obj.export(file_type='glb',include_normals=False))

def read(path):
    # Deliberately restricted to the uncompressed contiguous local GLBs emitted above.
    d = path.read_bytes()
    assert d[:4]==b'glTF'
    n = struct.unpack_from('<I',d,12)[0]
    j = json.loads(d[20:20+n])
    def view(index):
        v = j['bufferViews'][index]
        assert 'byteStride' not in v and v['buffer']==0
        s = n+28+v.get('byteOffset',0)
        return d[s:s+v['byteLength']]
    def accessor(i):
        a = j['accessors'][i]
        c = dict(VEC3=3,VEC2=2,SCALAR=1)[a['type']]
        dtype = {5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        return np.frombuffer(view(a['bufferView']),dtype,count=a['count']*c,
                             offset=a.get('byteOffset',0)).reshape(-1,c)
    [p] = j['meshes'][0]['primitives']
    tex = j['materials'][p['material']]['pbrMetallicRoughness']['baseColorTexture']
    image = j['images'][j['textures'][tex['index']]['source']]
    assert image['mimeType']=='image/png' and tex.get('texCoord',0)==0
    pix = np.array(Image.open(io.BytesIO(view(image['bufferView']))).convert('RGB'))
    return (accessor(p['attributes']['POSITION']),accessor(p['indices']).reshape(-1,3),
            accessor(p['attributes']['TEXCOORD_0']),pix)

def linear(rgb):
    v = rgb.astype(float)/255
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)

def sample(tex,coords):
    # Clamp on image boundaries. Bilinear interpolation after sRGB decode.
    wh = np.array(tex.shape[1::-1])
    p = np.clip(coords*wh-.5,0,wh-1)
    q = np.floor(p).astype(int)
    result = np.zeros((len(p),3))
    for x in (0,1):
        for y in (0,1):
            ii = np.minimum(q+[x,y],wh-1)
            weight = np.prod(1-np.abs(p-(q+[x,y])),axis=1)
            result += weight[:,None]*tex[ii[:,1],ii[:,0]]
    return result

def reduce2(tex):
    t = np.pad(tex,((0,tex.shape[0]%2),(0,tex.shape[1]%2),(0,0)),mode='edge')
    return t.reshape(t.shape[0]//2,2,t.shape[1]//2,2,3).mean((1,3))

for pad in (0,4,8):
    atlas = xatlas.Atlas()
    atlas.add_mesh(src.astype('f4'),tri.astype('u4'))
    pack = xatlas.PackOptions()
    if explore:
        pack.resolution = 128
    else:
        pack.resolution = 0
        pack.texels_per_unit = 800.0
    pack.padding = pad
    atlas.generate(pack_options=pack)
    vm,faces,uv = atlas[0]
    w,h = atlas.width,atlas.height
    assert np.array_equal(vm[faces],tri) and atlas.chart_count==6
    # Only the last UV per position survives the deliberately broken weld.
    welded = np.zeros((len(src),2))
    for idx,val in zip(vm,uv):
        welded[idx] = val
    # Remove diagonal midpoints to isolate the actual boundary of each UV chart.
    mask = np.array([[np.count_nonzero(src[t[(i+1)%3]]-src[t[(i+2)%3]])==1
                      for i in range(3)] for t in tri]).ravel()
    assert mask.sum()==24
    center = np.array([[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]])
    edge = np.array([[.01,.495,.495],[.495,.01,.495],[.495,.495,.01]])
    for mode,amount in [('weld',pad),('split',0),('extend',pad)]:
        if mode=='extend' and pad==0:
            continue
        path = out/f'uv_{pad}_{mode}.glb'
        im = bake(uv,faces,h,w,amount)
        if mode=='weld':
            export(path,src,tri,welded,im)
        else:
            export(path,src[vm],faces,uv,im)
        v,f,tc,px = read(path)
        assert np.max(np.abs(v[f]-src[tri]))<1e-8 and np.array_equal(np.array(im),px)
        tex = linear(px)
        for level in range(5):
            for location,bc in [('interior',center),('edge_band',edge)]:
                coords = (bc@tc[f]).reshape(-1,2)
                observed = sample(tex,coords)
                expected = linear(colors[np.repeat(labels,len(bc))])
                if location=='edge_band' and not explore:
                    expected,observed = expected[mask],observed[mask]
                err = np.max(abs(observed-expected),axis=1)
                rows.append(dict(file=path.name,padding=pad,extend=amount,mode=mode,atlas_w=w,
                     atlas_h=h,vertices=len(v),triangles=len(f),level=level,location=location,
                     probes=len(err),over_0p05=int((err>.05).sum()),worst=round(float(err.max()),6)))
            tex = reduce2(tex)
with (out/'atlas.csv').open('w',newline='',encoding='utf-8') as fp:
    writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print('ATLAS_ROWS',len(rows))
