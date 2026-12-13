"""Independent numerical counterexamples. No images generated. All measures are diagnostic, not perceptual thresholds."""
import csv,json,hashlib,datetime as dt
from pathlib import Path
D=Path(__file__).resolve().parent
def compare(delta,err,tol):
    # Interval on signed offset. Accept only if whole interval fits.
    lo,hi=delta-err,delta+err
    return '通过' if lo>=-tol and hi<=tol else '未通过' if lo>tol or hi< -tol else '未定'
uncertainty=[{'delta_mm':d,'bound_mm':e,'threshold_mm':1,'verdict':compare(d,e,1)} for d,e in [(0.8,.1),(.8,.3),(1.1,.3),(1.4,.3),(-1.4,.3)]]
assert [a['verdict'] for a in uncertainty]==['通过','未定','未定','未通过','未通过']
# The same-set histogram of colours cannot tell an assignment swap.
palette={'L':(2,4,9),'R':(7,1,5)}
swapped={'L':palette['R'],'R':palette['L']}
assert sorted(palette.values())==sorted(swapped.values()) and palette!=swapped
result={'bounds':uncertainty,'color_swap':{'same_histogram':True,'wrong_binding':['L','R']}}
vis=D.parents[1]/'web/visibility/results.csv'
if vis.exists():
    records=list(csv.DictReader(vis.open(encoding='utf-8-sig')))
    checks=[{k:r[k] for k in ('ref','candidate','width','tilt','full_any','full_over8')} for r in records if r['ref']=='reference' and r['candidate']=='omit_fine']
    assert len(checks)==6
    assert [int(r['full_any']) for r in checks if int(r['tilt'])==0]==[0]*3
    assert sorted(int(r['full_over8']) for r in checks if int(r['tilt'])==38)==[0,615,1230]
    result['prior']={'file':'web/visibility/results.csv','sha256':hashlib.sha256(vis.read_bytes()).hexdigest(),'pairs':checks}
print(json.dumps(result,ensure_ascii=False,indent=1))
