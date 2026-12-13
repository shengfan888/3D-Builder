from pathlib import Path
from datetime import datetime,timezone
import subprocess,os,sys,time
D=Path(__file__).resolve().parent
B=Path(os.environ.get("LAB_BLENDER",str(D/'.runtime'/'blender-4.5.5-windows-x64'/'blender.exe')))
def run(key,blend,script,args):
    cmd=[str(B),'-b','--factory-startup','--disable-autoexec','-t','3']
    if blend: cmd.append(str(D/'out'/'source.blend'))
    cmd+=['--python-exit-code','17','--python',str(D/script),'--']+args
    now=datetime.now(timezone.utc)
    log=D/'logs'/(now.strftime('%Y%m%dT%H%M%SZ_')+key+'.txt')
    print(log,flush=True)
    with log.open('wb') as out:
        out.write((now.isoformat()+'\n'+subprocess.list2cmdline(cmd)+'\n').encode()); out.flush()
        s=time.perf_counter()
        ret=subprocess.run(cmd,cwd=D,stdout=out,stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
        out.write(('\nreturn_code=%d elapsed_sec=%.4f\n'%(ret.returncode,time.perf_counter()-s)).encode())
    if ret.returncode:
        print(log.read_text(encoding='utf8',errors='replace')[-2200:]);sys.exit(ret.returncode)
if __name__=='__main__':
    (D/'logs').mkdir(exist_ok=True);(D/'out').mkdir(exist_ok=True)
    for key in (sys.argv[1:] or ['make','reopen','roundtrips','controls']):
        run(key,key in ['reopen','controls'],'probe.py',[key])
