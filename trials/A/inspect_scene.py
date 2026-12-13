import bpy, os
from pathlib import Path
base = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base / 'input.blend'),load_ui=False,use_scripts=False)
def props(o):
    return {k:repr(v) for k,v in o.items()} if o else {}
for s in bpy.data.scenes:
    print('scene',s.name,props(s),s.unit_settings.system,s.unit_settings.scale_length,s.world)
for c in bpy.data.collections:
    print('collection',c.name,props(c),c.hide_viewport,c.hide_render)
for o in bpy.data.objects:
    print('obj',o.name, o.type, props(o), o.data, props(o.data), 'parent',o.parent, 'collections',list(o.users_collection),'hidden', o.hide_get(),o.hide_viewport,o.hide_render,'show',o.display_type,'loc',o.location[:],'dim',o.dimensions[:], 'mats',[(m.name,m.link) for m in o.material_slots])
    if o.type=='MESH':
        print('mesh',len(o.data.vertices), len(o.data.polygons), 'attrs',list(o.data.attributes.keys()))
    for mod in o.modifiers:
        print('mod',mod.name,mod.type,getattr(mod,'object',None), mod.show_viewport,mod.show_render, getattr(mod,'operation',None))
for m in bpy.data.materials:
    print('mat',m.name,m.users,props(m),m.diffuse_color[:], m.use_nodes)
    if m.use_nodes:
        for n in m.node_tree.nodes:
            print('node',n.name,[(i.name,i.default_value[:],i.is_linked) for i in n.inputs if i.type=='RGBA'])
for p in bpy.ops.export_scene.gltf.get_rna_type().properties:
    if any(w in p.identifier for w in ('extras','custom','apply','visible','render','selection','hierarchy','empty','attribute','unused','collection','camera','light','animation','material','edge','point','active_scene','export_yup')):
        print('setting',p.identifier,p.default)
