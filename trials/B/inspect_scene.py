import bpy, os, hashlib
from pathlib import Path
here = Path(__file__).resolve().parent
src = here / "input.blend"
print("input sha256", hashlib.sha256(src.read_bytes()).hexdigest())
bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
def props(x):
    return {k: v.to_list() if hasattr(v, 'to_list') else v.to_dict() if hasattr(v,'to_dict') else str(v) for k,v in x.items()}
print("scenes",[(s.name, props(s), s.render.engine) for s in bpy.data.scenes])
for c in bpy.data.collections:
    print("COLLECTION",c.name, props(c), c.hide_viewport,c.hide_render, [o.name for o in c.objects])
for ob in bpy.data.objects:
    print("OBJECT", ob.name, ob.type, props(ob), "parent",getattr(ob.parent,'name',None), "pos",list(ob.location),"dim",list(ob.dimensions),"hide_vph",ob.hide_viewport,ob.hide_render,ob.hide_get(),"visible",ob.visible_get(), "display",ob.display_type)
    if ob.data:
        print("DATA",ob.data.name, ob.data.users,props(ob.data))
    if ob.type=='MESH':
        print("GEOM",len(ob.data.vertices),len(ob.data.polygons),[(s.name,s.link) for s in ob.material_slots],[(m.name,m.type,m.show_viewport,m.show_render,getattr(m,'operation',None),getattr(getattr(m,'object',None),'name',None),getattr(m,'solver',None)) for m in ob.modifiers])
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        print("EVALUATED",len(ev.data.vertices),len(ev.data.polygons))
for m in bpy.data.materials:
    print("MATERIAL",m.name,m.users,list(m.diffuse_color),m.use_nodes,props(m))
    if m.use_nodes:
        for n in m.node_tree.nodes:
            print("NODE",n.name,n.type,[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value,i.is_linked) for i in n.inputs if hasattr(i,'default_value') and i.name in {'Base Color','Alpha','Metallic','Roughness'}])
print("GLB options", list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
