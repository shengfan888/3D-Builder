"""Blender 4.5.5 mirrored UV and tangent handedness probe."""
import bpy,csv,sys,json,struct
from pathlib import Path
import numpy as np

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bpy.data.meshes.new('UVPair')
mesh.from_pydata([(x*.02,y*.02,0) for y in (0,1) for x in (-1,0,1)],[],
                  [(0,1,4),(4,3,0),(1,2,5),(5,4,1)])
mesh.update()
uv = mesh.uv_layers.new(name='UVMap')
for loop in mesh.loops:
    i = loop.vertex_index
    uv.data[loop.index].uv = (1-abs(i%3-1),i//3)
ob = bpy.data.objects.new('UVPair',mesh)
bpy.context.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
mesh.calc_tangents(uvmap='UVMap')
# Independent reference from Blender's source loops. Blender XYZ -> glTF X,Z,-Y.
src_bitangent = np.array([(l.bitangent.x,l.bitangent.z,-l.bitangent.y) for l in mesh.loops])
assert np.allclose(src_bitangent,[0,0,-1])
path = out/'mirror.glb'
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',
        export_texcoords=True,export_normals=True,export_tangents=True,export_animations=False)
b = path.read_bytes()
n = struct.unpack_from('<I',b,12)[0]
j = json.loads(b[20:20+n])
def read(i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    assert 'byteStride' not in v
    w = dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4)[a['type']]
    dtype = {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    start = 28+n+v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(b,dtype,offset=start,count=w*a['count']).reshape(-1,w)
p = j['meshes'][0]['primitives'][0]
v,t,norm,tan = [read(p['attributes'][k]) for k in ('POSITION','TEXCOORD_0','NORMAL','TANGENT')]
faces = read(p['indices']).reshape(-1,3)
rows = []
for k,f in enumerate(faces):
    dp = v[f[1:]]-v[f[0]]
    duv = t[f[1:]]-t[f[0]]
    derivative = np.linalg.solve(duv,dp)
    increasing_v = derivative[1]/np.linalg.norm(derivative[1])
    # The exporter stores V_glTF = 1 - V_Blender. A raw +V comparator reverses every result.
    assert np.allclose(increasing_v,-src_bitangent[0])
    bitangent_ref = src_bitangent[0]
    for mode in ('use_w','force_positive','force_negative'):
        sign = tan[f,3:4] if mode=='use_w' else (1 if mode=='force_positive' else -1)
        bitangent = np.cross(norm[f],tan[f,:3])*sign
        align = bitangent@bitangent_ref
        rows.append(dict(mode=mode,face=k,side='left' if v[f,0].mean()<0 else 'right',
            vertices=len(v),tangent_w=float(tan[f[0],3]),
            min_alignment=round(float(align.min()),7),bad_corners=int((align<.9999).sum()),
            bad_if_raw_plus_v=int(((bitangent@increasing_v)<.9999).sum())))
with (out/'tangent.csv').open('w',newline='',encoding='utf-8') as fp:
    writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print('TANGENT_ROWS',len(rows))
