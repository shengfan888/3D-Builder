"""Two constructive examples. No guesses concerning a historical asset."""
from itertools import product
import json
def assignment(views):
    # A rigid part has a single location. Distinguish independent fits from a joint fit.
    return dict(singly=[bool(s) for s in views],pairwise=[bool(a&b) for i,a in enumerate(views) for b in views[i+1:]],joint=sorted(set.intersection(*views)))
ok=assignment([{'a','b'},{'b','c'},{'a','b','c'}])
bad=assignment([{'a','b'},{'b','c'},{'a','c'}])
assert ok['joint']==['b'] and not bad['joint'] and all(bad['singly']+bad['pairwise'])
# A target mark is made by separate parts and has no unique carrier. Compare edited and reference projections at different scales.
ref=['10001','01010','00100','01010','10001']
candidate=['10001','01010','00010','01010','10001']
def graph(mask):
    pts={(x,y) for y,row in enumerate(mask) for x,val in enumerate(row) if val=='1'}
    n=len(pts)
    center=(sum(x for x,y in pts)/n,sum(y for x,y in pts)/n)
    k=0
    while pts:
        todo=[pts.pop()];k+=1
        while todo:
            x,y=todo.pop()
            near={(x+i,y+j) for i,j in product((-1,0,1),repeat=2)}&pts
            todo+=list(near);pts-=near
    return dict(count=n,components_8=k,center=center)
a,b=map(graph,[ref,candidate])
assert a['count']==b['count']==9 and (a['components_8'],b['components_8'])==(1,3)
print(json.dumps(dict(shared_solution=[ok,bad],mark_projection=[a,b]),indent=2))
