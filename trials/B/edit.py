"""Edit only the dot0 material. Save the native file first, then export visible parts."""
import bpy
import hashlib
from pathlib import Path
here = Path(__file__).resolve().parent
source = here / 'input.blend'
before = hashlib.sha256(source.read_bytes()).hexdigest()
assert before == 'ee1571ea069461edddc196050ca8a0a0ae51cb0e3df35c189c12cc01633ba178'
assert bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=True, use_scripts=False) == {'FINISHED'}
scene = bpy.context.scene
target, = [o for o in scene.objects if o.get("part_id") == "dot0"]
other, = [o for o in scene.objects if o.get("part_id") == "dot1"]
plate, = [o for o in scene.objects if o.get("part_id") == "sole-A"]
hotspot, = [o for o in scene.objects if o.get("kind") == "action"]
assert set(o for o in scene.objects if o.visible_get() and not o.hide_render) == {target, other, plate, hotspot}
assert target.data.users == 1 and target.data != other.data
blue = target.active_material
assert blue == other.active_material and blue.users == 2
assert len(target.material_slots) == 1
red = blue.copy()
red.name = 'Red'
shader, = [node for node in red.node_tree.nodes if node.type == 'BSDF_PRINCIPLED']
base = shader.inputs['Base Color']
assert not base.is_linked and base.default_value[2] > 0.75
rgba = (0.8, 0.035, 0.035, 1.0)
base.default_value = red.diffuse_color = rgba
target.active_material = red
bpy.context.view_layer.update()
assert other.active_material == blue and blue.users == red.users == 1
print("CHANGED", target.name, target['part_id'], list(red.diffuse_color), list(base.default_value))
print("UNCHANGED", other.name, other['part_id'], list(blue.diffuse_color))
print("World orientation of hole",bpy.data.objects['Hole'].matrix_world)
assert bpy.ops.wm.save_as_mainfile(filepath=str(here/'result.blend'), check_existing=False, compress=True) == {'FINISHED'}
# The glTF exporter evaluates all modifiers without applying them to the saved authoring scene.
assert bpy.ops.export_scene.gltf(filepath=str(here/'result.glb'), check_existing=False,
    export_format='GLB', use_visible=True, use_renderable=True, use_active_scene=True,
    export_extras=True, export_apply=True, export_materials='EXPORT', export_yup=True,
    export_animations=False, export_normals=True, export_cameras=False, export_lights=False) == {'FINISHED'}
assert before == hashlib.sha256(source.read_bytes()).hexdigest()
for path in (here/'result.blend', here/'result.glb'):
    print('Output',path.name,path.stat().st_size,'sha256',hashlib.sha256(path.read_bytes()).hexdigest())
