"""Fixture-only fail-closed controls, exercised by the maintainer."""
import json, os, sys, shutil, uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import *
from isolate import w

def checks(record):
    root=BASE/'tests'/('controls-'+uuid.uuid4().hex[:8])
    root.mkdir()
    outcome=[]
    def blocked(label,f):
        try:f()
        except (ValueError,RuntimeError,OSError,KeyError) as e:
            outcome.append(dict(name=label,reason=str(e)[:240]))
        else:raise RuntimeError('unexpected acceptance: '+label)
    for bad in ['..',r'..\jobs',str(HERE),'cup-0000000000000000/../../other']:
        blocked('invalid_job_id',lambda:job_path(bad))
    job=job_path(record)
    current=preaccept(job)
    require(current['id']==record,'correct reference invalid')
    for problem in ['cup.glb','inspection-read-decision.json','brief.json','viewer.html','web.json']:
        clone=root/problem/record
        clone.mkdir(parents=True)
        (clone/'sealed').mkdir()
        for n in [*RECEIPTS,'ready.json']:copy(job/n,clone/n)
        for n in ['cup.glb','cup.blend']:copy(job/'sealed'/n,clone/'sealed'/n)
        preaccept(clone)
        f=(clone/'sealed'/problem if problem=='cup.glb' else clone/problem)
        f.write_bytes(b'{}')
        blocked('replaced_'+problem,lambda:preaccept(clone))
    tmp=root/'allowed.txt'
    tmp.write_bytes(b'allowed')
    regular(tmp)
    os.link(tmp,root/'second-link')
    blocked('hardlinked_output',lambda:regular(tmp))
    # Keep the correct kernel isolation in place, deliberately request the wrong identity at attestation.
    original=w.attest
    with Box(root/'wrong-identity') as b:
        try:
            w.attest=lambda handle,expected: original(handle,expected+'-1')
            (b.ro/'trial.py').write_text("open('unexpected','wb').close()",encoding='utf8')
            blocked('unverified_identity',lambda:b.python('trial.py'))
            require(not (b.work/'unexpected').exists(),'worker ran before token validation')
        finally:w.attest=original
    for prior in ['cup-6fb34b9bb5994f86','cup-522648674e044aa1']:
        if (BASE/'jobs'/prior/'stopped.json').is_file():
            blocked('refused_previous_'+prior,lambda:preaccept(job_path(prior)))
    baseline=hashfile(BASE/'accepted'/record/'cup.glb')
    blocked('duplicate_version',lambda:accept(record,read(BASE/'accepted'/record/'review.json')))
    require(baseline==hashfile(BASE/'accepted'/record/'cup.glb'),'accepted data modified')
    write(root/'report.json',dict(original_ready=True,denials=outcome,protected=True))
    print(root,len(outcome))

if __name__=='__main__':checks(sys.argv[1])
