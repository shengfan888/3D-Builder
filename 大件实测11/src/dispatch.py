"""Trusted dispatcher based on figure08/job.py + production06.isolate. Distinct jobs, read-only inputs, no shared writes."""
from pathlib import Path
import os,sys,uuid,shutil,time,json
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent;root=here.parent;prj=root.parent
sys.path.insert(0,str(prj/'production06'))
from isolate import BASE,Box,regular,require,real_directory,prepare,hashfile,write,read,BLENDER
def cp(p,q):
 regular(p,160*1024**2)
 require(not q.exists(),'target exists')
 shutil.copyfile(p,q);require(hashfile(p)==hashfile(q),'copy')
def check():
 prepare()
 require(read(BASE/'tests/isolation-c10cad502b5f/report.json')['pass'],'isolation')
 for line in (prj/'production06/reports/SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,p=line.split('  ',1);require(hashfile(prj/'production06'/p)==h,'framework changed')
def call(task,mode='build',version='r1'):
 k,a=task.split('-');require(k in ['lucy','dragon','drill'] and a in 'AKBCRTLPHJWOV','key')
 folder=root/version/task;folder.mkdir(parents=True,exist_ok=True)
 run=BASE/'jobs'/('detail11-'+mode+'-'+task.lower()+'-'+uuid.uuid4().hex[:9])
 step='produce.py' if mode=='build' else 'verify.py'
 files=['model.blend','model.glb','report.json'] if mode=='build' else ['observed.npz','verify.json']
 require(not any((folder/q).exists() for q in files),'already sealed')
 with Box(run) as b:
  if mode=='build':
   f=root/'evidence'/k/(a+'.npz')
   require(read(f.with_suffix('.json'))['hash']==hashfile(f),'stale')
   cp(f,b.ro/'evidence.npz')
   write(b.ro/'job.json',dict(id=task,arm=a))
  else:
   for n in ['model.glb','report.json']:cp(folder/n,b.ro/n)
   cp(folder/'cameras.json',b.ro/'cameras.json')
  cp(here/step,b.ro/step)
  hashes={f.name:hashfile(f) for f in b.ro.iterdir()}
  print('start',task,run,flush=True)
  try:
   tok=b.go(BLENDER,['--background','--factory-startup','--disable-autoexec','--threads','4','--python-exit-code','19','--python',b.ro/step],350)
  except Exception:
   if (b.work/'error.txt').exists():print((b.work/'error.txt').read_text('utf8'))
   raise
 require(tok['appcontainer'] and not tok['exit'] and hashes=={f.name:hashfile(f) for f in b.ro.iterdir()},'unsealed')
 sealed=run/'sealed';sealed.mkdir()
 for n in files:cp(b.work/n,sealed/n);cp(sealed/n,folder/n)
 seal=dict(identity=tok['sid'],appcontainer=tok['appcontainer'],job=run.name,input=hashes,outputs={n:hashfile(sealed/n) for n in files})
 write(run/'seal.json',seal);write(folder/(mode+'-seal.json'),seal)
 m=read(folder/files[-1])
 print('complete',task,mode,str(m)[:375],flush=True)
if __name__=='__main__':
 check()
 mode,ver=sys.argv[1:3]
 for job in sys.argv[3:]:call(job,mode,ver)
