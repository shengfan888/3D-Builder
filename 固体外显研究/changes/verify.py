"""Offline formula checks and registry validation. Does not interpret photos."""
import csv,json,math,itertools,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
def rows(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def need(ok,why):
    if not ok:raise ValueError(why)
changes=rows('changes.csv')
need(list(changes[0])==['id','name','scope','examples','risks','tests'],'schema mismatch')
need([r['id'] for r in changes]==[f'C{i:02d}' for i in range(1,70)],'ids')
need(all(len(r)==6 and all(v.strip() for v in r.values()) for r in changes),'missing data')
need(len(set(r['name'] for r in changes))==len(changes),'duplicate')
tot=json.loads((root/'temporal_totals.json').read_text('utf8'))
pc=tot['stage_profile_ITE']
need(sum(pc.values())==tot['clips'] and sum(n for key,n in pc.items() if '0' in key[::2])==tot['flags']['missing_before_or_after'],'profile')
tests=[]
def add(name,refs,primary,separation):
    need(primary==0 and separation>0,name)
    tests.append({'case':name,'refs':refs,'baseline_difference':primary,'new_difference':separation})
# Root-of-unity sampling: cycles per second 10 and -2 differ by one full revolution at each frame sampled at 12 Hz.
def circle(f,n):
    return [(math.cos(2*math.pi*f*k/n),math.sin(2*math.pi*f*k/n)) for k in range(n)]
def gap(n):return round(max(math.dist(a,b) for a,b in zip(circle(10,n),circle(-2,n))),10)
add('轮辐采样 12→13 Hz','C05 C67',gap(12),gap(13))
# A point on a closed orbit may have identical beginning and end poses.
def orbit_gap(times):return round(max(math.dist((math.cos(2*math.pi*t),math.sin(2*math.pi*t)),(1,0)) for t in times),10)
add('静止与一圈运动 加入中间时刻','C02 C04 C69',orbit_gap([0,1]),orbit_gap([0,.5,1]))
# A 1D silhouette with a fixed opaque mask. Unknown positions do not prove fractures.
allx=set(range(12))
cut={5,6}
def gapmask(m):return len(((allx-cut)-m)^(allx-m))
add('完整杆与断杆 移走遮挡','C28 C29 C60',gapmask(cut),gapmask(set()))
# At x=0 the objects' projected silhouettes coincide. A translated view separates silhouettes at different depths.
def projections(B):
    return len({(-B/z) for z in (2,3)})-1
add('前后重叠的标记 变更横向基线','C59 C60 C64',projections(0),projections(1))
# Simplified diffuse intensity I=rho*light, no saturation.
add('色变与光变 让两样本受同一照明','C50 C61',abs(.5*.25-.25*.5),abs(.5*.5-.25*.5))
# Rows sampled at y/1000 s. Vertical edge x=0 moving 100 px/s and static tilted edge x=y/10 coincide.
def scan(reverse):
    return max(abs((100-y if reverse else y)/10-y/10) for y in range(101))
add('移动竖边与静止斜边 倒转读出顺序','C01 C66',scan(False),scan(True))
# A calibrated test distinguishes persistent absence from aliasing at one viewport position.
def point_samples(offset):
    return sum(2.2<=i+offset<2.4 for i in range(5))
add('不存在的线与未取样的线 偏移采样点','C68',point_samples(.5),point_samples(.3))
# Verify all links to the C registry.
need(all(all(t in {r['id'] for r in changes} for t in row['refs'].split()) for row in tests),'unknown reference')
ids=json.loads((root/'key_counts.json').read_text('utf8'))
need(ids['would_lose_by_name']==tot['clips']-tot['unique_names']==ids['rows_in_duplicate_groups']-ids['duplicate_groups'],'name collisions')
with (root/'formula.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(tests[0].keys()))
    writer.writeheader();writer.writerows(tests)
print('PASS rows',len(changes),'time annotations',tot['clips'],'constructed counterexamples',len(tests))
for case in tests:print(*case.values())
