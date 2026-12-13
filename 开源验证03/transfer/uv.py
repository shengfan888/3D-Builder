"""Blender exporter. 20 mm square source cards at 0 and 1 mm, facing outward."""
import bpy
import sys
from pathlib import Path

out = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)

def make_card(name, sheets, source):
    verts, faces = [], []
    for top, z_mm in sheets:
        start = len(verts)
        points = [(0, 0), (1, 0), (1, 1), (0, 1)] if source else [
            (.1, .1), (.9, .1), (.9, .9), (.1, .9), (.3, .6)]
        verts += [(x*.02, y*.02, z_mm*.001) for x, y in points]
        for f in ([(0, 1, 2, 3)] if source else [(j, (j+1)%4, 4) for j in range(4)]):
            face = [start+i for i in f]
            faces.append(face if top else face[::-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Print')
    for loop in mesh.loops:
        x, y, z = mesh.vertices[loop.vertex_index].co
        u = .05 + .35*x/.02
        layer.data[loop.index].uv = ((1-u if z else u, .05+.9*y/.02)
                                     if source else (-1, -1))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj

both = make_card('both', [(False, 0), (True, 1)], True)
sources = [make_card('lower', [(False, 0)], True), make_card('upper', [(True, 1)], True)]
for case, lower, separate in [('near', .2, False), ('shift', .6, False), ('split', .6, True)]:
    bpy.ops.object.select_all(action='DESELECT')
    for top, z in enumerate((lower, .8)):
        obj = make_card(('upper_' if top else 'lower_') + case, [(top, z)], False)
        mod = obj.modifiers.new('UV', 'DATA_TRANSFER')
        mod.object = sources[top] if separate else both
        mod.use_loop_data = True
        mod.data_types_loops = {'UV'}
        mod.loop_mapping = 'POLYINTERP_NEAREST'
        mod.layers_uv_select_src = 'Print'
        mod.layers_uv_select_dst = 'NAME'
        obj.select_set(True)
    bpy.context.view_layer.update()
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(out/(case+'.glb')),
        use_selection=True, export_apply=True, export_texcoords=True, export_animations=False)
print('Blender', bpy.app.version_string)
