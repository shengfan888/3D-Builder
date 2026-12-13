import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from measure import *
# Seven skew rays against an enclosing triangle surface. Odd parity implies an interior point.
def audit(tag,surface):
    i=lookup(tag);j=lookup(surface)
    vertices=geo[i]
    ix=np.concatenate([accessor(p['indices']).reshape(-1,3) for p in gl['meshes'][N[j]['mesh']]['primitives']])
    tri=geo[j][ix]
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    e1=b-a;e2=c-a
    rng=np.random.default_rng(283)
    result=[]
    for ray in rng.normal(size=(7,3)):
        r=ray/np.linalg.norm(ray)
        h=np.cross(r,e2);det=(e1*h).sum(axis=1)
        good=abs(det)>1e-10
        rec=1/np.where(good,det,1)
        counts=[]
        for k in range(0,len(vertices),32):
            s=vertices[k:k+32,None,:]-a
            u=(s*h).sum(axis=2)*rec
            q=np.cross(s,e1)
            v=(q*r).sum(axis=2)*rec
            t=(q*e2).sum(axis=2)*rec
            counts.extend((good&(u>=0)&(v>=0)&(u+v<=1)&(t>1e-6)).sum(axis=1))
        result.append(np.array(counts)%2)
    votes=np.sum(result,axis=0)
    return dict(part=tag,against=surface,vertices=len(vertices),triangles=len(tri),allInside=int(sum(votes==7)),allOutside=int(sum(votes==0)),ambiguous=int(sum((votes>0)&(votes<7))))
rows=[audit('HERO raised boot shin scarlet','HERO raised boot calf'),audit('HERO delicate closed mouth','HERO sculpted face and jaw'),audit('BLUE_closed right lilac eyelid','BLUE_sculpted continuous face and cranium'),audit('HERO raised boot ankle blade','HERO raised boot calf')]
print(rows)
(E/'occlusion.json').write_text(json.dumps(rows,indent=2),'utf8')
