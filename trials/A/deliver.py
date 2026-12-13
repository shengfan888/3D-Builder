import bpy, os, hashlib, json, struct, math
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from collections import Counter
base=Path(__file__).resolve().parent
src=base/'input.blend'
dst=base/'result.blend'
glb=base/'result.glb'
red=(1.,0.,0.,1.)
def read(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)=={'FINISHED'}
    bpy.context.view_layer.update()
def mat_sig(m):
    p=m.node_tree.nodes['Principled BSDF']
    return (m.diffuse_color[:],p.inputs['Base Color'].default_value[:],
            m.use_fake_user,dict(m.items()),[(i.name,repr(i.default_value) if i.type in ('VALUE','INT') else i.default_value[:]) for i in p.inputs if i.type in ('VALUE','INT','RGBA','VECTOR') and i.name!='Base Color'])
def objects_sig():
    def geom_sig(mesh):
        mesh.calc_loop_triangles()
        return [v.co[:] for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons], [t.vertices[:] for t in mesh.loop_triangles]
    dg=bpy.context.evaluated_depsgraph_get()
    return {o.name:(o.type,dict(o.items()),o.hide_get(),o.hide_viewport,o.hide_render,
        [r[:] for r in o.matrix_world],[(m.name,m.type,m.operation,m.solver,m.object.name,m.show_viewport,m.show_render) for m in o.modifiers],
        geom_sig(o.data) if o.type=='MESH' else None,
        geom_sig(o.evaluated_get(dg).data) if o.type=='MESH' else None) for o in bpy.data.objects}
def verify_web():
    buf=glb.read_bytes()
    magic,ver,n,jslen,jstype=struct.unpack_from('<4sIIII',buf)
    assert (magic,ver,n,jstype)==(b'glTF',2,len(buf),0x4E4F534A)
    doc=json.loads(buf[20:20+jslen])
    blen,btype=struct.unpack_from('<II',buf,20+jslen)
    data=buf[28+jslen:]
    assert len(data)==blen and btype==0x004E4942
    def values(k):
        a=doc['accessors'][k]
        bv=doc['bufferViews'][a['bufferView']]
        offset=bv.get('byteOffset',0)+a.get('byteOffset',0)
        fmt='<'+{'SCALAR':'1','VEC3':'3'}[a['type']]+{5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']]
        stride=bv.get('byteStride',struct.calcsize(fmt))
        return [struct.unpack_from(fmt,data,offset+i*stride) for i in range(a['count'])]
    nodes=doc['nodes']
    assert {x['name'] for x in nodes}=={'Sole','Hotspot','TwinDot_L','TwinDot_R'} and len(nodes)==4
    assert sorted(doc['scenes'][doc['scene']]['nodes'])==list(range(4))
    assert len(doc['meshes'])==3 and len(doc['materials'])==3
    dg=bpy.context.evaluated_depsgraph_get()
    def key(v): return tuple(round(x,5) for x in v)
    def yup(v): return Vector((v.x,v.z,-v.y))
    for node in nodes:
        o=bpy.data.objects[node['name']]
        assert node['extras']==dict(o.items())
        assert 'matrix' not in node and not node.get('children')
        t=Vector(node.get('translation',(0.,0.,0.)))
        assert (t-yup(o.matrix_world.translation)).length<1e-6
        q=node.get('rotation',(0.,0.,0.,1.))
        M=Matrix.LocRotScale(t,Quaternion((q[3],*q[:3])),Vector(node.get('scale',(1.,1.,1.))))
        if o.type=='EMPTY':
            assert 'mesh' not in node
            print('Hotspot verified',node)
            continue
        pm=doc['meshes'][node['mesh']]['primitives']
        assert len(pm)==1 and pm[0].get('mode',4)==4
        p=pm[0]
        mat=doc['materials'][p['material']]
        assert mat['name']==o.active_material.name
        color=mat['pbrMetallicRoughness']['baseColorFactor']
        assert max(abs(x-y) for x,y in zip(color,o.active_material.diffuse_color)) < 1e-6
        positions=[M@Vector(v) for v in values(p['attributes']['POSITION'])]
        ids=[v[0] for v in values(p['indices'])]
        assert len(ids)%3==0
        g=[tuple(positions[j] for j in ids[i:i+3]) for i in range(0,len(ids),3)]
        obj=o.evaluated_get(dg)
        mesh=obj.data
        mesh.calc_loop_triangles()
        b=[tuple(yup(obj.matrix_world@mesh.vertices[j].co) for j in tri.vertices) for tri in mesh.loop_triangles]
        def volume(ts): return math.fsum(a.dot(b.cross(c))/6 for a,b,c in ts)
        def area(ts): return math.fsum((b-a).cross(c-a).length/2 for a,b,c in ts)
        assert len(g)==len(b) and abs(volume(g)-volume(b))<1e-6 and abs(area(g)-area(b))<1e-5
        a1=[v for tri in g for v in tri]
        a2=[v for tri in b for v in tri]
        assert all(any((v-w).length<1e-6 for w in a2) for v in positions)
        assert all(any((v-w).length<1e-6 for w in positions) for v in a2)
        print('Verified',o.name, node['extras'],mat['name'],color,len(g),'triangles', 'volume',volume(g),'area',area(g))
        if o.name=='Sole':
            from mathutils.bvhtree import BVHTree
            tree=BVHTree.FromPolygons(a1,[tuple(range(i,i+3)) for i in range(0,len(a1),3)],all_triangles=True)
            def depth(x,y): return tree.ray_cast((x,y,1),(0,0,-1))[3]
            tests=[(0.,0.,None),(.415,-.18,.93),(.415,0.,.93),(.415,.18,.93),(.415,-.09,.89),(.415,.09,.89),(.1,0.,.89)]
            for x,y,target in tests:
                d=depth(x,y)
                print('Ray at',x,y,'distance',d)
                assert d is None if target is None else abs(d-target)<1e-5
def main():
    digest=hashlib.sha256(src.read_bytes()).hexdigest()
    print('Input SHA256',digest)
    read(src)
    baseline=objects_sig()
    materials={m.name:mat_sig(m) for m in bpy.data.materials}
    assigned={o.name:[s.name for s in o.material_slots] for o in bpy.data.objects}
    target,=[o for o in bpy.data.objects if o.get('part_id')=='dot0']
    assert target.data.users==1 and len(target.material_slots)==1
    original=target.active_material
    assert original.name=='Blue' and original.users==2
    unique=original.copy()
    unique.name='Red'
    unique.diffuse_color=red
    node=unique.node_tree.nodes['Principled BSDF']
    assert not node.inputs['Base Color'].is_linked
    node.inputs['Base Color'].default_value=red
    target.material_slots[0].material=unique
    assigned[target.name]=['Red']
    bpy.context.view_layer.update()
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)=={'FINISHED'}
    read(dst)
    assert objects_sig()==baseline
    assert assigned=={o.name:[s.name for s in o.material_slots] for o in bpy.data.objects}
    assert materials=={m.name:mat_sig(m) for m in bpy.data.materials if m.name!='Red'}
    assert mat_sig(bpy.data.materials['Red'])==(red,red,*materials['Blue'][2:])
    print('Reloaded output verified. Geometry, booleans, transforms, visibility, properties and original materials preserved.')
    assert bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_apply=True,export_extras=True,use_visible=True,use_renderable=True,export_animations=False,export_yup=True)=={'FINISHED'}
    verify_web()
    assert hashlib.sha256(src.read_bytes()).hexdigest()==digest
    for f in (dst,glb): print(f.name, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest())
    print('All checks passed.')
if __name__=='__main__':
    main()
