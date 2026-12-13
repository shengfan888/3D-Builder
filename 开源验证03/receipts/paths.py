"""Run in Blender, with -- <new results directory>."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import bpy

src = Path(__file__).resolve().parents[1] / 'handoff' / 'trial5'
out = Path(sys.argv[-1])
rows = []
for mode in ('external', 'packed', 'linked'):
    file = src / ('external.blend' if mode == 'linked' else mode + '.blend')
    if mode == 'linked':
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(file), link=True) as (avail, dest):
            assert 'Swatch' in avail.objects
            dest.objects = ['Swatch']
        bpy.context.scene.collection.objects.link(dest.objects[0])
    else:
        assert bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False) == {'FINISHED'}
    image = next(img for img in bpy.data.images if img.name.startswith('surface'))
    assert bool(image.packed_file) == (mode == 'packed')
    for absolute, packed, local in itertools.product((False, True), repeat=3):
        args = dict(absolute=absolute, packed=packed, local=local)
        paths = bpy.utils.blend_paths(**args)
        files = {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else None
                 for p in paths} if absolute else None
        rows.append(dict(mode=mode, **args, paths=paths, file_hashes=files))
        print(mode, args, paths)

(out / 'paths.json').write_text(json.dumps(dict(blender=bpy.app.version_string, rows=rows),
                                          indent=2), encoding='utf8')
