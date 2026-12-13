"""Counterexamples to marginal-only or channel-blind checks. No real object testing."""
from collections import Counter
import json
def pairs(m):
 a=Counter();b=Counter();joint={}
 for i,k in enumerate(m):
    a[i//2]+=k;b[i%2]+=k;joint[str((i//2,i%2))]=k
 return {'margins':[list(a.values()),list(b.values())],'joint':joint}
cases=[pairs(m) for m in ([25]*4,[45,5,5,45],[50,0,0,50])]
assert all(v['margins']==[[50,50],[50,50]] for v in cases)
# Linear spread approximations. Uniform illumination gives identical observations, the impulse does not.
kernels=([0,0,1,0,0],[0,.25,.5,.25,0])
assert sum(kernels[0])==sum(kernels[1]) and kernels[0]!=kernels[1]
# Near and far layer observations. Intentionally source depth from the wrong surface.
layers=[('pane',2),('object',3)]
def check(n,d):return any(pair==(n,d) for pair in layers)
assert not check('object',2) and check('object',3)
print(json.dumps({'joint':cases,'uniform_response':[sum(k) for k in kernels],'point_response':kernels,'layers':layers,'object_depth_2_matches':check('object',2),'codepoints':[hex(ord(c)) for c in ['A','\u0410']]},indent=1))
