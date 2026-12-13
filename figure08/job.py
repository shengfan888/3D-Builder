"""Per-order dispatch for figures-08. All Blender code runs inside distinct Windows AppContainers."""
from pathlib import Path
import os,sys,json,time,shutil,re,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'production06'))
from isolate import BASE,Box,regular,require,real_directory,prepare,hashfile,write,read,BLENDER
ORDER=BASE/'jobs/figures-08'
PROPOSE=ORDER/'proposals'
GATE=BASE/'tests/isolation-c10cad502b5f/report.json'
ALL=['plinth','regalia','hero','blue','dome']
def copy(p,q):
    regular(p,300*1024**2)
    require(not q.exists(),'existing destination')
    shutil.copyfile(p,q)
    require(hashfile(p)==hashfile(q),'bad copy')
def check_environment():
    prepare()
    require(read(GATE)['pass'] is True,'isolation status')
    for line in (ROOT/'production06/reports/SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,p=line.split('  ',1)
        require(hashfile(ROOT/'production06'/p)==h,'framework changed: '+p)
    for p in (ORDER,PROPOSE,ORDER/'review'):real_directory(p)
def job(name,mode,source,view,width,samples):
    check_environment()
    require(re.fullmatch('[a-z0-9-]{1,35}',name),'bad id')
    require(mode in ('stage','build','blend','glb'),'bad mode')
    require(view in ('front','side','back','reverse','blue','dome','hero','rear','none','domeback','blueback','low','heroalt','herohead','wide','photo4','photo5','photo6','photo7'),'view')
    path=ORDER/name
    with Box(path) as b:
        copy(HERE/'order.json',b.ro/'order.json')
        copy(HERE/'stage.py',b.ro/'stage.py')
        copy(HERE/'angles.json',b.ro/'angles.json')
        if mode in ('stage','build'):
            parts=ALL if source=='all' else source.split(',')
            require(set(parts)<=set(ALL),'parts')
            for q in parts:copy(PROPOSE/(q+'.py'),b.ro/(q+'.py'))
        else:
            require(re.fullmatch('[a-z0-9-]{1,35}',source),'bad ref')
            parts=ALL
            snap=ORDER/source/'sealed'
            real_directory(snap)
            f='figures.'+mode
            require(hashfile(snap/f)==read(ORDER/source/'seal.json')['files'][f],'stale sealed source')
            copy(snap/f,b.ro/f)
        write(b.ro/'params.json',dict(attempt=name,mode=mode,source=source,parts=parts,view=view,width=int(width),samples=int(samples)))
        manifest={f.name:hashfile(f) for f in b.ro.iterdir()}
        write(path/'dispatch.json',dict(expected=manifest,gate=hashfile(GATE),time=time.time()))
        print(path,mode,view,flush=True)
        try:
            token=b.go(BLENDER,['--background','--factory-startup','--disable-autoexec','--threads','6','--python-exit-code','19','--python',b.ro/'stage.py'],440)
        except Exception:
            if (b.work/'diagnostic.txt').is_file():
                regular(b.work/'diagnostic.txt',20000)
                print((b.work/'diagnostic.txt').read_text('utf8')[:4500])
            raise
    require(manifest=={f.name:hashfile(f) for f in b.ro.iterdir()},'input changed')
    real_directory(b.work)
    regular(b.work/'measured.json',4000000)
    data=read(b.work/'measured.json')
    require(data['attempt']==name and data['completed'] is True,'receipt')
    print(data['groups'],flush=True)
    files=['measured.json']
    if mode=='build':files+=['figures.blend','figures.glb']
    if view!='none':files+=['preview.png']
    dest=path/'sealed'
    dest.mkdir()
    for n in files:copy(b.work/n,dest/n)
    write(path/'seal.json',dict(files={n:hashfile(dest/n) for n in files},identity=token['sid'],mode=mode,name=name))
    print({f:(dest/f).stat().st_size for f in files},flush=True)
if __name__=='__main__':job(*sys.argv[1:])
