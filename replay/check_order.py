"""Confirm that the GLB fallback admits only permutations of intact triangles."""
import json
import struct
from run import ROOT, triangle_order_only

class Memory:
    def __init__(self,b):
        self.b=b
    def is_file(self):
        return True
    def read_bytes(self):
        return self.b

src=ROOT/'blenderlab/out/full.glb'
b=src.read_bytes()
n=struct.unpack_from('<I',b,12)[0]
doc=json.loads(b[20:20+n])
p=next(m for m in doc['meshes'] if m['name']=='Sphere')['primitives'][0]
def offset(i):
    a=doc['accessors'][i]
    v=doc['bufferViews'][a['bufferView']]
    return 28+n+v.get('byteOffset',0)+a.get('byteOffset',0)

i=offset(p['indices'])
j=offset(p['attributes']['POSITION'])
size={5121:1,5123:2,5125:4}[doc['accessors'][p['indices']]['componentType']]
def swap(k,n):
    return b[:k]+b[k+n:k+2*n]+b[k:k+n]+b[k+2*n:]

for test,data,expected in [
    ('swap_triangles',swap(i,3*size),True),
    ('flip_winding',swap(i,size),False),
    ('duplicate_triangle',b[:i]+b[i+3*size:i+6*size]+b[i+3*size:],False),
    ('position_bit',b[:j]+bytes([b[j]^1])+b[j+1:],False),
    ('json_mesh_name',b.replace(b'Sphere',b'SpherX',1),False),
    ('truncated',b[:-1],False)]:
    assert data!=b
    observed=bool(triangle_order_only(src,Memory(data)))
    print(test,'expected_order_only',expected,'observed',observed)
    assert expected==observed
