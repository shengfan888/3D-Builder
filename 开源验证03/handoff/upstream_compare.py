"""Read upstream hard_gate_pass alongside task-specific independent tests, never change inputs."""
import json,sys,subprocess,time,hashlib,os
from pathlib import Path
H=Path(__file__).resolve().parent
exe=Path(os.environ.get('LAB_BLENDER',H.parents[1]/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
target=H/sys.argv[1];assert target.parent.resolve()==H and not target.exists()
target.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
tool=H/'.vendor/inspect_asset.py'
assert sha(tool)=='0bc7a5d85b5d5fdd4ddea66184242814a6785e25958c3ba7440e17d159fbbd17'
rows=[]
def run(label,filepath,expected):
 before=sha(filepath)
 rec=target/(label+'.json')
 cmd=[str(exe),'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','17','--python',str(tool),'--','--input',str(filepath),'--output',str(rec)]
 start=time.perf_counter()
 with (target/(label+'.log')).open('wb') as f:r=subprocess.run(cmd,cwd=target,stdout=f,stderr=subprocess.STDOUT)
 e={'case':label,'command':cmd,'sha':before,'exit':r.returncode,'browser_task':expected,'seconds':round(time.perf_counter()-start,3)}
 if rec.is_file() and r.returncode==0:
  data=json.loads(rec.read_text('utf8'))
  e.update(gate=data['hard_gate_pass'],issues=data['issues'],triangles=data['totals']['triangles'])
 rows.append(e)
 print(label,r.returncode,expected,e.get('gate'),e.get('triangles'),flush=True)
 assert before==sha(filepath)
for lab,file in [('trial4','browser'),('trial4','swatch'),('var1','result')]:
 for r in json.loads((H/lab/(file+'.json')).read_text('utf8'))['rows']:
  run(file+'_'+r['name'],H/lab/(r['name']+'.glb'),r.get('pass',r.get('matchesReference')))
(target/'rows.json').write_text(json.dumps(rows,indent=2),'utf8')
