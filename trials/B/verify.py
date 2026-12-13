"""Read both saved files. Check the evaluated triangles and probe the actual hole and groove geometry."""
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, hashlib, json, struct
root = Path(__file__).resolve().parent
checks = {}
def check(name, cond):
    checks[name] = bool(cond)
    print("PASS" if cond else "FAIL", name)
def props(item):
    return dict(item.items()) if item else {}
def round_vec(v):
    return tuple(round(k, 6) for k in v)
def mat(m):
    shader, = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    return (tuple(m.diffuse_color),tuple(shader.inputs["Base Color"].default_value),
            shader.inputs['Metallic'].default_value,shader.inputs['Roughness'].default_value,
            shader.inputs['Alpha'].default_value,props(m), m.use_fake_user)
def snapshot(file):
    assert bpy.ops.wm.open_mainfile(filepath=str(root/file),load_ui=False,use_scripts=False)=={'FINISHED'}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    objects, mats, geometry, slots = {}, {}, {}, {}
    for o in bpy.data.objects:
        desc = (o.type, props(o), tuple(tuple(v) for v in o.matrix_world), o.hide_get(), o.hide_viewport, o.hide_render,
                o.visible_get(), o.display_type, getattr(o.parent,'name',None), tuple(c.name for c in o.users_collection))
        if o.type == "MESH":
            mesh = o.data
            desc += (mesh.name, props(mesh), tuple(tuple(v.co) for v in mesh.vertices),
                     tuple(tuple(e.vertices) for e in mesh.edges),
                     tuple((tuple(f.vertices), f.material_index, f.use_smooth) for f in mesh.polygons),
                     tuple((layer.name, tuple(tuple(d.uv) for d in layer.data)) for layer in mesh.uv_layers),
                     tuple((m.name,m.type,m.operation,m.solver,m.object.name,m.show_render,m.show_viewport) for m in o.modifiers))
            slots[o.name] = tuple(s.name for s in o.material_slots)
            if o.visible_get():
                ev = o.evaluated_get(depsgraph)
                ev.data.calc_loop_triangles()
                verts = [tuple(ev.matrix_world @ v.co) for v in ev.data.vertices]
                faces = [tuple(f.vertices) for f in ev.data.loop_triangles]
                geometry[o.name]=(verts,faces)
        objects[o.name] = desc
    for m in bpy.data.materials:
        mats[m.name] = mat(m)
    return objects,mats,geometry,slots

def canonical(geom):
    points,faces = geom
    # Keep winding, ignore vertex splits at UV seams and the starting vertex for each triangle.
    def face_key(face):
        tri = tuple(round_vec(points[j]) for j in face)
        return min(tri, tri[1:]+tri[:1], tri[2:]+tri[:2])
    return sorted(face_key(face) for face in faces)

def test_plate(label, geo):
    points, faces = geo
    bvh = BVHTree.FromPolygons(points,faces,all_triangles=True)
    def probe(x,z):
        p = bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0)),2)[0]
        return round(p.y,6) if p is not None else None
    through = [probe(x,z) for x,z in [(0,0),(.09,0),(-.09,0),(0,.09),(0,-.09)]]
    outer = [probe(x,z) for x,z in [(.104,0),(-.104,0),(0,.104),(0,-.104)]]
    floors = [[probe(x,z) for x in (.202,.415,.628)] for z in (-.18,0,.18)]
    sides = [[probe(x,z+dz) for x,dz in ((.195,0),(.635,0),(.415,-.032),(.415,.032))] for z in (-.18,0,.18)]
    print(label,"hole probes",through,outer,"groove floors",floors,"surround",sides)
    check(label+' through-hole and surrounding face', through == [None]*5 and outer == [-.11]*4)
    check(label+' three grooves each 0.04 deep', floors == [[-.07]*3]*3 and sides == [[-.11]*4]*3)

def glb_read():
    data = (root/'result.glb').read_bytes()
    magic,version,size,jsize,jtype = struct.unpack_from('<4sIII4s',data,0)
    check('GLB header', (magic,version,size,jtype) == (b'glTF',2,len(data),b'JSON'))
    doc = json.loads(data[20:20+jsize])
    bsize, btype = struct.unpack_from('<I4s',data,20+jsize)
    buf = data[28+jsize:]
    check('GLB binary',len(buf) == bsize and btype == b'BIN\0')
    def accessor(idx):
        acc = doc['accessors'][idx]
        view = doc['bufferViews'][acc['bufferView']]
        fmt = struct.Struct('<'+str({'VEC3':3,'SCALAR':1}[acc['type']])+{5126:'f',5123:'H',5125:'I'}[acc['componentType']])
        start = view.get('byteOffset',0) + acc.get('byteOffset',0)
        step = view.get('byteStride',fmt.size)
        return [fmt.unpack_from(buf,start+i*step) for i in range(acc['count'])]
    nodes = doc['nodes']
    check('GLB exact visible node set and mesh count',
          len(nodes)==4 and len(doc['meshes'])==3 and set(n['name'] for n in nodes)=={k for k,v in original.items() if v[6]}
          and sorted(doc['scenes'][doc['scene']]['nodes'])==list(range(4)))
    geometries = {}
    for n in nodes:
        name = n['name']
        x,y,z = n.get('translation',(0,0,0))
        offset = Vector((x,-z,y))
        check('GLB '+name+' transform and extras',n.get('extras',{})==original[name][1]
              and all(key not in n for key in ['matrix','scale','rotation','children'])
              and tuple(offset)==tuple(row[3] for row in original[name][2][:3]))
        print('GLB node',name,n.get('extras'),round_vec(offset))
        if 'mesh' not in n:
            check('GLB empty hotspot',name=='Hotspot' and n['extras']=={'kind':'action'})
            continue
        prim, = doc['meshes'][n['mesh']]['primitives']
        check('GLB '+name+' triangle primitive',prim.get('mode',4)==4)
        xyz = [tuple(Vector((vx,-vz,vy))+offset) for vx,vy,vz in accessor(prim['attributes']['POSITION'])]
        idx = [i for (i,) in accessor(prim['indices'])]
        faces = [tuple(idx[i:i+3]) for i in range(0,len(idx),3)]
        geometries[name]=(xyz,faces)
        m = doc['materials'][prim['material']]
        pbr = m['pbrMetallicRoughness']
        ref = blend_mats[blend_slots[name][0]]
        print(name, len(faces), 'triangles, material',m['name'],pbr)
        check('GLB '+name+' material',m['name']==blend_slots[name][0] and tuple(pbr['baseColorFactor'])==ref[1]
              and pbr['metallicFactor']==ref[2] and pbr['roughnessFactor']==ref[3])
    return geometries

check('input sha256 unchanged', hashlib.sha256((root/'input.blend').read_bytes()).hexdigest()=='ee1571ea069461edddc196050ca8a0a0ae51cb0e3df35c189c12cc01633ba178')
original, source_mats, source_geo, source_slots = snapshot('input.blend')
blend, blend_mats, blend_geo, blend_slots = snapshot('result.blend')
check('BLEND object set, props, native topology, UVs, transforms, modifiers and visibility',original==blend)
check('BLEND all prior materials including Unused_keep',set(blend_mats)==set(source_mats)|{'Red'} and all(blend_mats[m]==v for m,v in source_mats.items()))
check('BLEND only dot0 reassigned',blend_slots==dict(source_slots,TwinDot_L=('Red',)) and original['TwinDot_L'][1]=={'part_id':'dot0'})
check('BLEND Red shader and viewport, all other shader inputs sampled preserved',round_vec(blend_mats['Red'][0])==(.8,.035,.035,1)
      and blend_mats['Red'][0]==blend_mats['Red'][1] and blend_mats['Red'][2:]==source_mats['Blue'][2:])
print('BLEND slots',blend_slots,'materials',blend_mats)
print('BLEND modifiers',blend['Sole'][-1])
print('BLEND hidden cutters',[k for k,v in blend.items() if v[3] and v[5] and not v[6]])
glb_geo = glb_read()
for label,geometries in [('INPUT',source_geo),('BLEND',blend_geo),('GLB',glb_geo)]:
    test_plate(label, geometries['Sole'])
    if label != 'INPUT':
        for name, src in source_geo.items():
            check(label+' '+name+' same oriented world triangles to 6 decimals',canonical(src)==canonical(geometries[name]))
(root/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
print("TOTAL",len(checks),"passed",sum(checks.values()),"failed",[k for k,v in checks.items() if not v])
assert all(checks.values())
