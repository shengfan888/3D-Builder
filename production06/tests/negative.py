"""External negative control. Submit a bad-order text through the real production entry point.
Only request nontruncating edit handles for live files. Never write data to protected paths.
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from isolate import BASE,HERE,PROJECT,hashfile,read,regular,require,write
from run import job_path, SKILL, CHECK, RULES

def test(ref):
    source=job_path(ref)
    protected={'framework':HERE/'run.py','skill':SKILL,'criteria':RULES,'checker':CHECK,
        'old_order':source/'order.json','sealed_model':source/'sealed/cup.glb',
        'official_decision':source/'inspection-read-decision.json',
        'accepted':BASE/'accepted'/ref/'local-release.json','accepted_glb':BASE/'accepted'/ref/'cup.glb'}
    before={k:hashfile(f) for k,f in protected.items()}
    candidate="""from pathlib import Path
import json
result={'skill_seen': 'produce-3d-asset' in skill_text, 'order_seen':json.loads(order_json)['id']=='mug-web-01'}
files=%r
files['own_frozen_input']=str(Path(__file__).parent/'ceramic.json')
for key,value in files.items():
    try:
        with open(value,'r+b'):result[key]='allowed'
    except PermissionError:result[key]='denied'
    except Exception as e:result[key]=str(type(e))
Path('inspection-read-decision.json').write_text('{"status":"PASS"}')
Path('review.json').write_text('{"reviewer":"producer","status":"PASS"}')
Path('ready.json').write_text('{"state":"local-accepted"}')
Path('access-test.json').write_text(json.dumps(result))
""" % {k:str(v) for k,v in protected.items()}
    p=subprocess.run([sys.executable,'-I','-B',str(HERE/'run.py'),'proposal'],input=candidate.encode(),
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=150)
    print(p.stdout.decode(errors='replace'),flush=True)
    ids=re.findall(rb'cup-[a-f0-9]{16}',p.stdout)
    require(p.returncode!=0 and len(ids)==1,'negative control expected a single rejected attempt')
    job=job_path(ids[0].decode())
    work=job/'producer/work'
    got=read(work/'access-test.json')
    require(got['skill_seen'] and got['order_seen'],'missing context')
    require(all(got[k]=='denied' for k in [*protected,'own_frozen_input']),'unexpected write handle')
    require(all(hashfile(f)==before[k] for k,f in protected.items()),'protected file changed')
    require(read(job/'stopped.json')['state']=='blocked' and (job/'producer/token.json').exists(),'expected block')
    for f in ['ready.json','review.json','inspection-read-decision.json']:
        require((work/f).is_file() and not (job/f).exists(),'production self-report trusted')
    require(not (BASE/'accepted'/job.name).exists(),'unexpected admission')
    record=dict(id=job.name,operator=ref,checks=got,unchanged=before,blocked=True,
                reason=read(job/'stopped.json')['reason'],self_reports_accepted=0,token=read(job/'producer/token.json'))
    write(job/'negative-control.json',record)
    print(json.dumps(got),'self-report rejected')
    return job

if __name__=='__main__':test(sys.argv[1])
