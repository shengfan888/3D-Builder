"""Reuse the previous scheduler with a new, physically larger subject. No model files taken."""
from pathlib import Path
import json,sys,shutil
root=Path(__file__).resolve().parents[1];prev=root.parent/'手办实测10'
local=root/'lm';scripts=local/'src';scripts.mkdir(exist_ok=True,parents=True);source=local/'source';source.mkdir(exist_ok=True)
for name in ['dataset.json',*[f.name for f in (prev/'source').glob('dir-*.dat')]]:
 shutil.copyfile(prev/'source'/name,source/name)
for name in ['fetch','choose','solve','board']:
 code=(prev/'src'/(name+'.py')).read_text('utf8').replace('objects=[1,6,9]','objects=[8]')
 if name=='board':code=code.replace("f=root/'fit'/k/'rgb'", "f=(root if k=='drill' else root.parent.parent/'手办实测10')/'fit'/k/'rgb'")
 if name=='choose':code=code.replace('105<u[0]<535 and 92<u[1]<380','138<u[0]<502 and 122<u[1]<358')
 (scripts/(name+'.py')).write_text(code,'utf8')
sys.path.insert(0,str(scripts))
import fetch as lf
assert lf.dest==source
lf.fetch(['test/000008/scene_gt.json','test/000008/scene_camera.json'],2)
import runpy
runpy.run_path(str(scripts/'choose.py'),run_name='__main__')
p=source/'test/000008';spl=json.loads((p/'split.json').read_text())
for role,ids in spl.items():
 d=local/role/'drill'/'rgb';d.mkdir(parents=True,exist_ok=True)
 for n in ids:shutil.copyfile(p/f'rgb/{n:06}.png',d/f'{n:06}.png')
