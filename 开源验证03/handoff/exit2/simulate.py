import bpy, os
from pathlib import Path
f=Path(os.environ['CASE_DIR'])
assert bpy.ops.export_scene.gltf(filepath=str(f/'piece.glb'),export_format='GLB')=={'FINISHED'}
def check():
 raise RuntimeError('test after export')
if os.environ['TEST_MODE']=='caught':
 try:check()
 except RuntimeError:print('caught locally')
elif os.environ['TEST_MODE']!='ok':check()
else:(f/'checked.txt').write_text('yes','ascii')
