"""Single set of offline synthetic silhouettes. No runtime camera access."""
import bpy,numpy as np,json,traceback,math,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import radians,sin,cos
I=Path(__file__).resolve().parent;W=Path.cwd()
def matrix(az,el,z,hold):
    a,e=radians(az),radians(el)
    ray=np.array([-sin(a)*cos(e),cos(a)*cos(e),-sin(e)])
    right=np.array([cos(a),sin(a),0.])
    R=np.stack([right,np.cross(ray,right),ray])
    pt=np.array([0,0,z])-6*ray;t=-R@pt
    w,h=(640,480) if hold else (408,408)
    k=np.array([[646,0,w/2-.5],[0,646,h/2-.5],[0,0,1.]])
    return R,t,k,w,h
def render(tree,v,az,el,z,hold):
    R,t,K,w,h=matrix(az,el,z,hold)
    def project():
        p=(v@R.T+t)@K.T
        return p[:,:2]/p[:,2:]
    coords=project();lo=np.floor(coords.min(0)).astype(int)-2;hi=np.ceil(coords.max(0)).astype(int)+3
    assert min(lo)>=0 and hi[0]<=w and hi[1]<=h,(lo,hi)
    yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]].reshape(2,-1)
    ray=np.column_stack([xx,yy,np.ones(len(xx))])@np.linalg.inv(K).T@R
    loc=Vector(-R.T@t);depth=np.zeros((h,w),np.float32)
    if hold:
        normals=np.zeros((h,w,3),np.float32);hit=[]
        for j,r in enumerate(ray):
            a,n,i,d=tree.ray_cast(loc,Vector(r))
            if a is not None:hit.append((j,*a,*n))
        data=np.array(hit);idx=data[:,0].astype(int)
        depth[yy[idx],xx[idx]]=data[:,1:4]@R[2]+t[2]
        normal=data[:,4:7]@R.T
        normals[yy[idx],xx[idx]]=normal*np.where(normal[:,2:]<0,1,-1)
        return depth,normals
    mask=np.zeros((h,w),np.uint8)
    mask[yy,xx]=np.fromiter((tree.ray_cast(loc,Vector(r))[2]!=None for r in ray),np.uint8,len(ray))
    return mask
def run():
    q=json.loads((I/'plan.json').read_text())
    with np.load(I/'reference.npz') as f:
        v=f['v'];faces=f['f']
    tree=BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True)
    z=.5*(v[:,2].min()+v[:,2].max());extent=float(np.ptp(v,axis=0).max())
    out={'extent':extent}
    for key in ['fit','hold']:
        rec=[];pixels=[]
        for a,e in q[key]:
            R,t,K,_,_=matrix(a,e,z,key=='hold')
            rec.append([R,t,K])
            pixels.append(render(tree,v,a,e,z,key=='hold'))
        for label,series in zip(['R','t','K'],zip(*rec)):
            out[key+label]=np.stack(series)
        if key=='hold':
            out['depth'],out['normals']=map(np.stack,zip(*pixels))
        else:
            out['mask']=np.stack(pixels)
    np.savez_compressed(W/'frames.npz',**out)
try:run()
except BaseException:
    (W/'trace.txt').write_text(traceback.format_exc(),encoding='utf8')
    raise

