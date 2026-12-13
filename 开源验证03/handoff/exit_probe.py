"""Save one valid GLB, then interrupt a later check in this isolated job."""
import subprocess,sys,os,json,hashlib,time
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1]
exe=Path(os.environ.get('LAB_BLENDER',R/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
out=D/sys.argv[1];assert out.parent.resolve()==D and not out.exists()
out.mkdir()
step=out/'simulate.py'
step.write_text("""import bpy, os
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
""",'utf8')
table=[]
for name in ('default','strict','caught','ok'):
 sub=out/name;sub.mkdir()
 cmd=[str(exe),'-b','--factory-startup','--disable-autoexec','-t','2',*(['--python-exit-code','17'] if name!='default' else []),'--python',str(step)]
 with (sub/'log.txt').open('wb') as f:
  r=subprocess.run(cmd,cwd=sub,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'CASE_DIR':str(sub),'TEST_MODE':name})
 file=sub/'piece.glb'
 row={'name':name,'status':r.returncode,'artifact':file.is_file(),'sha':hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None,'check':(sub/'checked.txt').is_file(),'command':cmd}
 print(name,r.returncode,row['artifact'],row['check'],row['sha']);table.append(row)
(out/'result.json').write_text(json.dumps(table,indent=2),'utf8')
