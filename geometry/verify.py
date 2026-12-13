"""Verify all rows, per-point data, content hashes and optional matching replay."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent

def read_table(base,name):
    with (base/name).open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            yield row

def read_all(base):
    total={}
    for fname,expected in [('results.csv',56),('followup.csv',46),('repair.csv',2),('sphere.csv',4)]:
        part={r['name']:r for r in read_table(base,fname)}
        assert len(part)==expected and not (set(part)&set(total))
        total.update(part)
    return total

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

rows=read_all(ROOT)
for name,row in rows.items():
    assert digest(ROOT/'artifacts'/(name+'.glb'))==row['sha256'],name
plate=[r for r in rows.values() if 'misses' in r]
checks=defaultdict(Counter)
for name in ('probes.csv','followup_probes.csv'):
    for row in read_table(ROOT,name):
        checks[row['name']][row['passed']]+=1
assert len(checks)==102
for r in plate:
    c=checks[r['name']]
    assert c['True']+c['False']==398
    assert c['False']==int(r['misses'])
    assert (c['False']==0 and r['global_pass']=='True' and r['euler']=='-2')==(r['combined_pass']=='True')
assert rows['raw_12']['faces']==rows['s16_to_182']['faces']=='182'
assert rows['raw_12']['combined_pass']=='True' and rows['s16_to_182']['combined_pass']=='False'
assert rows['omit_fine']['fine_misses']=='21' and rows['omit_bore']['bore_small_misses']=='65'
assert rows['box_open']['open_top_task_pass']=='True' and rows['box_repaired']['solid_task_pass']=='True'
def counts(seq):
    return dict(total=len(seq),global_ok=sum(r['global_pass']=='True' for r in seq),
                combined_ok=sum(r['combined_pass']=='True' for r in seq),
                false_accept=sum(r['combined_pass']=='False' and r['global_pass']=='True' for r in seq))
summary=dict(total_rows=len(rows),unique_glbs=len({r['sha256'] for r in rows.values()}),plate=counts(plate),
             unique_plate=counts(list({r['sha256']:r for r in plate}.values())),
             endpoint_measurements=sum(sum(c.values()) for c in checks.values()),
             probe_flips=sum(int(r['probe_flips']) for r in plate),
             files={n:digest(ROOT/n) for n in ['run.py','followup.py','requirements.txt','probes.csv','followup_probes.csv']})
if len(sys.argv)>1:
    ref=Path(sys.argv[1])
    old=read_all(ref)
    changes={name:[k for k in row if k!='elapsed_ms' and row[k]!=old[name][k]] for name,row in rows.items()}
    summary['changed_rows']={n:keys for n,keys in changes.items() if keys}
    summary['same_point_data']=all(digest(ROOT/n)==digest(ref/n) for n in ('probes.csv','followup_probes.csv'))
print(json.dumps(summary,indent=2))
(ROOT/'verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
if len(sys.argv)>1 and (summary['changed_rows'] or not summary['same_point_data']):
    sys.exit('Replay differs from original outputs')
