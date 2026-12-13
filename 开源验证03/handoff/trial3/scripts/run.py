"""Run in a new directory under handoff/. Keep both failures and successes."""
import hashlib,json,sys,time,subprocess,datetime as dt,os,shutil
from pathlib import Path
D=Path(__file__).resolve().parent; R=D.parents[1]
root=D/sys.argv[1]
assert root.parent.resolve()==D and not root.exists()
root.mkdir()
exe=Path(os.environ.get('LAB_BLENDER',R/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
master=R/'blenderlab/out/source.blend'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=digest(master)
assert before=='ee1571ea069461edddc196050ca8a0a0ae51cb0e3df35c189c12cc01633ba178'
def run(name,cmd,cwd=D):
    start=time.perf_counter()
    rec=dict(start=dt.datetime.now(dt.timezone.utc).isoformat(),command=list(map(str,cmd)),cwd=str(cwd))
    with (root/(name+'.log')).open('wb') as log:
        r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=cwd,env={**os.environ,'LAB_OUT':str(root),'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
    rec.update(exit=r.returncode,seconds=round(time.perf_counter()-start,3))
    with (root/'calls.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(rec)+'\n')
    print(name,r.returncode,rec['seconds'],flush=True)
    if r.returncode:
        print((root/(name+'.log')).read_text('utf8',errors='replace')[-1200:]);raise SystemExit(r.returncode)
def blender(job,src=None):
    run(job,[exe,'--background','--factory-startup','--disable-autoexec','-t','2',*([src] if src else []),'--python-exit-code','17','--python',D/'blender.py','--',job])
mode=sys.argv[2] if len(sys.argv)>2 else 'both'
if mode in ('morph','both'):
    blender('build',master);blender('export',root/'mixed.blend');blender('recheck',root/'mixed.blend')
    if (D/'measure.mjs').is_file():run('measure',['node',D/'measure.mjs'],R/'web')
if mode in ('files','both'):
    blender('files')
    for change in ('baseline','replace','absent'):
        if change=='replace':shutil.copyfile(root/'green.png',root/'surface.png')
        if change=='absent':(root/'surface.png').rename(root/'unreferenced.png')
        blender('check_'+change)
    shutil.copyfile(root/'red.png',root/'surface.png')
    if (D/'texcheck.mjs').is_file():run('texcheck',['node',D/'texcheck.mjs'],R/'web')
assert before==digest(master)
(root/'provenance.json').write_text(json.dumps(dict(source=before,blender=digest(exe),scripts={s.name:digest(s) for s in D.iterdir() if s.suffix in ['.mjs','.py']}),indent=2),'utf8')
