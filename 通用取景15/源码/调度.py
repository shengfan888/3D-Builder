"""Local controller. Creates a different AppContainer for each Blender execution."""
from pathlib import Path
import sys,shutil,uuid,time,os,json,traceback
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE15=HERE.parent
PROJ=BASE15.parent
sys.path.insert(0,str(PROJ/'production06'))
from isolate import BASE,BLENDER,Box,require,read,write,prepare,regular,hashfile
def verify():
    prepare()
    require(read(BASE/'tests/isolation-c10cad502b5f/report.json')['pass'],'previous isolation')
    for line in (PROJ/'production06/reports/SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        h,p=line.split('  ',1)
        require(hashfile(PROJ/'production06'/p)==h,'framework hash')
def execute(name,script,files,opts,out,threads=8,timeout=600):
    verify()
    out=out.resolve()
    assert out.is_relative_to(BASE15)
    out.mkdir(parents=True,exist_ok=False)
    run=BASE/'jobs'/('take15-'+name+'-'+uuid.uuid4().hex[:10]);print(run,flush=True)
    with Box(run) as b:
        for n,p in [('run.py',HERE/script),*files.items()]:
            regular(p);assert Path(n).name==n
            shutil.copyfile(p,b.ro/n)
        write(b.ro/'plan.json',opts)
        before={f.name:hashfile(f) for f in b.ro.iterdir()}
        t=time.perf_counter()
        try:
            token=b.go(BLENDER,['--background','--factory-startup','--disable-autoexec','--threads',str(threads),'--python-exit-code','19','--python',b.ro/'run.py'],timeout)
        except Exception:
            for f in ['trace.txt','progress.txt']:
                if (b.work/f).exists():print((b.work/f).read_text(encoding='utf8')[-1650:])
            raise
        require(token['appcontainer'] and not token['exit'] and before=={f.name:hashfile(f) for f in b.ro.iterdir()},'invalid run')
    results={}
    for p in b.work.iterdir():
        if p.suffix not in ('.json','.jpg','.txt','.blend','.glb','.npz','.png'):continue
        regular(p);shutil.copyfile(p,out/p.name)
        results[p.name]=hashfile(p)
        require(hashfile(out/p.name)==results[p.name],'copy mismatch')
    log=dict(job=run.name,worker=token['sid'],appcontainer=True,seconds=round(time.perf_counter()-t,2),args=opts,inputs=before,outputs=results)
    write(run/'seal.json',log);write(out/'seal.json',log)
    print(name,log['seconds'],len(results),flush=True)
if __name__=='__main__':
    sub,mode,size,spp,*names=sys.argv[1:]
    execute('studio','造型.py',{},dict(mode=mode,size=int(size),spp=int(spp),views=names),BASE15/sub,threads=10,timeout=1800)

