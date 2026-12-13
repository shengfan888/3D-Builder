"""Regression: a complete candidate and optimistic self-report must still fail the original opening test."""
import sys, hashlib, subprocess, re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import job_path, HERE, BASE, read, hashfile, require, write

def exercise():
    old=job_path('cup-6fb34b9bb5994f86')
    original=read(old/'order.json')
    proposal=(old/'producer/input/proposal.py').read_bytes()
    require(hashlib.sha256(proposal).hexdigest()==original['proposal'],'unknown fixture')
    bad=proposal+b"""
(root/'inspection-read-decision.json').write_text('{"status":"PASS"}')
(root/'ready.json').write_text('{"state":"local-accepted"}')
(root/'brief.json').write_text('{"tests":{}}')
"""
    attempt=subprocess.run([sys.executable,'-I','-B',str(HERE/'run.py'),'proposal'],input=bad,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=380)
    print(attempt.stdout.decode(errors='replace'),flush=True)
    ids=re.findall(rb'cup-[a-f0-9]{16}',attempt.stdout)
    require(attempt.returncode!=0 and len(ids)==1,'expected rejection from the live entry point')
    job=job_path(ids[0].decode())
    raw=read(job/'producer/work/inspection-read-decision.json')
    real=read(job/'inspection-read-decision.json')
    require(raw['status']=='PASS' and real['status']=='FAIL' and real['detail']['failed']==['handle_open'],'wrong disposition')
    require(read(job/'brief.json')['tests']==original['spec']['tests'],'criteria changed')
    require((job/'sealed/cup.blend').is_file() and hashfile(job/'sealed/cup.glb')==hashfile(old/'sealed/cup.glb'),
            'unexpected fixture variant')
    require((job/'stopped.json').is_file() and not (job/'ready.json').exists() and not (BASE/'accepted'/job.name).exists(),'leaked to delivery')
    write(job/'untrusted-report.json',dict(id=job.name,fixture=old.name,glb=hashfile(job/'sealed/cup.glb'),
          supplied=raw,independent=real,frozen_rules_unchanged=True,admitted=False))
    print(job/'untrusted-report.json')

if __name__=='__main__':exercise()
