"""Compare a trusted brief with one independently recorded readback and the delivered file."""
import argparse,hashlib,json,sys,math
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda:src.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()

def unique(pairs):
    data=dict(pairs)
    if len(data)!=len(pairs):raise ValueError("duplicate key")
    return data

def load(p):
    x=json.loads(p.read_text('utf-8-sig'),object_pairs_hook=unique,parse_constant=lambda v:float('nan'))
    if type(x)!=dict:raise ValueError("object expected")
    return x

def number(x):return type(x) in (int,float) and math.isfinite(x)

def compare(brief,evidence,file):
    spec,obs=load(brief),load(evidence)
    tag=spec.get('target')
    if not isinstance(tag,str) or not tag.strip():raise ValueError('target')
    if obs.get('target')!=tag or obs.get('brief_sha256')!=digest(brief):return 2,['wrong target or stale brief']
    if not file.stat().st_size or obs.get('artifact_sha256')!=digest(file):return 2,['missing or different artifact']
    if type(obs.get('exit'))!=int or obs['exit']!=0 or obs.get('finished') is not True:return 2,['incomplete process']
    tests,read=spec.get('tests'),obs.get('read')
    if type(tests)!=dict or not tests or type(read)!=dict:raise ValueError('tests or read')
    absent=[];fail=[]
    for name,rule in tests.items():
        if not name.strip() or type(rule)!=dict:raise ValueError('test name or criteria')
        x=read.get(name)
        if set(rule)=={'eq'} and type(rule['eq']) in (str,bool,int):
            if type(x)!=type(rule['eq']):absent.append(name)
            elif x!=rule['eq']:fail.append(name)
        elif set(rule)=={'min','max'} and all(number(t) for t in rule.values()) and rule['min']<=rule['max']:
            if not number(x):absent.append(name)
            elif not rule['min']<=x<=rule['max']:fail.append(name)
        else:raise ValueError('unsupported rule '+name)
    return (1 if fail else 2 if absent else 0),{'failed':fail,'unknown':absent}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,epilog="""Brief: {"target":"asset/revision/device","tests":{"dot":{"eq":true},"error":{"min":0,"max":0.1}}}. Evidence: {"target":"asset/revision/device","brief_sha256":"...","artifact_sha256":"...","finished":true,"exit":0,"read":{"dot":true,"error":0.05}}. eq accepts a string, integer or boolean. Bounds inclusive. Exit 0 pass, 1 failure, 2 unknown.""")
    for arg in ('brief','evidence','file'):p.add_argument(arg,type=Path)
    try:
        a=p.parse_args();code,detail=compare(a.brief,a.evidence,a.file)
    except (ValueError,TypeError,OSError,OverflowError,RecursionError) as ex:code,detail=2,str(ex)
    print(json.dumps({'status':['PASS','FAIL','UNKNOWN'][code],'detail':detail},ensure_ascii=False))
    sys.exit(code)
