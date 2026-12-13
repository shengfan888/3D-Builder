"""Three deterministic counterexamples to independent checks on isolated states."""
from pathlib import Path
import csv,math,json,random,hashlib
D=Path(__file__).resolve().parent
features=(D.parent/'framework/features.csv').read_bytes()
known={x['id'] for x in csv.DictReader(features.decode('utf-8-sig').splitlines())}
items=list(csv.DictReader((D/'challenge.csv').read_text('utf-8-sig').splitlines()))
assert len(items)>=8 and all(len(it)==4 and all(it.values()) and set(it['ids'].split())<=known for it in items)
gap=lambda t:abs(t-.25)-.02
assert all(gap(t)>0 for t in (0,.5,1)) and gap(.25)<0
# Dynamic stochastic tile pair, repeats from the same seed. Static pair in material coordinates vs redraw.
rng=random.Random(6173)
frames=[set(rng.sample(range(400),60)) for _ in range(8)]
def overlap(f):
    return [len(a&b) for a,b in zip(f,f[1:])]
control=overlap([frames[0]]*8)
redraw=overlap(frames)
assert len(set(len(q) for q in frames))==1 and min(control)>max(redraw)
# Far from the band edge. gamma=(cos(t),sin(t),0), offset w radial*cos(t/2)+vertical*sin(t/2)
# central normal tangent cross offset equals radial*sin(t/2) - vertical*cos(t/2)
def prod(t):
    return round(math.cos(t/2),8)
assert prod(2*math.pi)==-1 and prod(4*math.pi)==1
result=dict(challenges=len(items),possible_gaps=sum(i['gap']!='无' for i in items),registry_rows=len(known),registry_sha256=hashlib.sha256(features).hexdigest(),
            distance=dict(three_pose_minimum=min(gap(t) for t in (0,.5,1)),continuous_min=gap(.25)),
            texture=dict(seed=6173,locations=400,marks=60,control=control,redraw=redraw),
            strip=dict(orientation_dot_after_one_loop=prod(2*math.pi),orientation_dot_after_two_loops=prod(4*math.pi)))
print(json.dumps(result,ensure_ascii=False,indent=2))
