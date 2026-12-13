from pathlib import Path
import sys,subprocess,concurrent.futures as cf,os
import dispatch as dp
r=Path(__file__).resolve().parents[1]
tasks=[k+'-'+a for a in 'BCAKRTL' for k in ['lucy','dragon','drill'] if k!='drill' or a not in 'RT']
mode=sys.argv[1];ver=sys.argv[2];subset=sys.argv[3:] or tasks
assert mode in ['build','verify','cross']
def one(name):
 actual='build' if mode=='build' else 'verify'
 d=r/ver/name;log=r/'logs'/f'{ver}-{mode}-{name}.log';log.parent.mkdir(exist_ok=True)
 if (d/(actual+'-seal.json')).exists():return 0
 if actual=='verify' and not (d/'cameras.json').exists():return 3
 with log.open('w',encoding='utf8') as f:
  rc=subprocess.run([sys.executable,'-B',str(r/'src/dispatch.py'),actual,ver,name],stdout=f,stderr=subprocess.STDOUT).returncode
 print(mode,name,'pass' if rc==0 else 'fail '+str(rc),flush=True)
 return rc
dp.check()
with cf.ThreadPoolExecutor(2) as pool:
 codes=list(pool.map(one,subset))
 print('failed or skipped',[name for name,code in zip(subset,codes) if code],flush=True)
 if any(codes):sys.exit(4)
