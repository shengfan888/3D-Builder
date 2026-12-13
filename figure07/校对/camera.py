"""Indicative camera fit with fixed objects. Reference marks are approximate hand-picked image points."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from measure import *
def point(key):
    if key=='finger':return extreme(267,0,1)
    if key=='heel':return extreme(302,2,-1)
    if key=='toe':return extreme(300,1,-1)
    if key=='head':return np.array([-52.,2.,828.])
    if key=='baseLeft':return np.array([-318.,-38.,-5.])
    if key=='baseRight':return np.array([319.,-39.,-5.])
    return center(int(key))
# No tail, sleeve tip or knee landmark is used to aim the camera.
marks={
7:[('head',457,239),('finger',795,281),('toe',547,1063),(350,192,958),(401,445,971),(443,343,793),(655,745,728),(643,705,1023),(644,794,1026),(191,412,481)],
6:[('head',470,307),('finger',700,242),('toe',382,1125),(401,373,952),(338,380,896),(655,557,776),(643,496,1105),(644,553,1120),(551,577,1166)],
5:[('head',579,381),('finger',263,354),('heel',545,1106),(338,635,907),(350,716,936),(443,647,843),(319,640,1046),(449,314,977),(552,339,1081)],
4:[('head',545,252),('finger',376,366),('heel',528,1064),(338,722,926),(350,807,990),(319,660,1063),(449,416,869),(552,457,972)]}
# Width and lowest red edge are used as soft constraints; the full rim is partly occluded.
base={7:[204,851,1330],6:[196,789,1291],5:[219,785,1291],4:[245,847,1266]}
seat=np.array([[23,-365],[243,-257],[319,-39],[243,207],[-16,292],[-242,208],[-316,-38],[-225,-262]])
basePts=np.concatenate([np.column_stack((seat*k,np.full(8,z))) for z,k in [(0,1.006),(-78,.974)]])
ends=np.array([extreme(i,2,-1) for i in (112,113,114,115)])
def basis(p):
    a,b=np.deg2rad(p[:2]);f=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)])
    r=np.array([np.cos(a),np.sin(a),0.]);u=np.cross(f,r);return r,u,f
def project(P,p):
    r,u,f=basis(p)
    offset=P-[0,0,400]
    return p[4:6]+ np.column_stack((offset@r,-offset@u))*p[3]/(1-(offset@f)[:,None]/p[2])
def calc(P,tgt,idx,includeBase=True):
    def err(p):
        x=project(basePts,p)
        obj=(project(P,p)-tgt).ravel()
        bb=np.array([x[:,0].min(),x[:,0].max(),x[:,1].max()])-base[idx]
        return np.r_[obj,bb*(1 if includeBase else 0),(p[2]-2100)*.015,(p[1]-8)*.64]
    def fit(p):
        eps=np.array([.002,.002,.25,.00005,.02,.02])
        for _ in range(25):
            b=err(p);J=np.array([(err(p+d)-b)/v for d,v in zip(np.diag(eps),eps)]).T
            step=np.linalg.lstsq(J,b,rcond=None)[0]
            step/=max(1,max(abs(step)/[12,6,380,.12,55,55]))
            choices=np.clip([p-step*s for s in (1,.5,.125,.025,0)],[-230,-15,1350,.48,250,460],[230,33,3800,1.7,800,1060])
            q=min(choices,key=lambda v:np.linalg.norm(err(v)))
            if np.linalg.norm(q-p)<.0001:break
            p=q
        return p
    init={7:[0],6:[45,65],5:[135,170,-155],4:[-130,-155,180]}[idx]
    return min([fit(np.array([az,8,2120,1.,530,710.])) for az in init],key=lambda v:np.linalg.norm(err(v)))
def run(idx):
    src=marks[idx]
    P=np.array([point(k) for k,_,_ in src])
    tgt=np.array([[x,y] for _,x,y in src])
    p=calc(P,tgt,idx)
    alt=calc(P,tgt,idx,False)
    out=project(P,p)
    residual=np.linalg.norm(out-tgt,axis=1)
    az=[]
    for k in range(len(P)):
        m=np.arange(len(P))!=k
        test=calc(P[m],tgt[m],idx)
        az.append(float(test[0]%360))
    dr=((np.array(az)-p[0]+180)%360)-180
    old={7:[.018,-1.88,.605,.016,0,.366],6:[1.372,-1.284,.348,-.013,.082,.396],5:[1.16,1.47,.774,.017,.038,.384],4:[-1.14,1.54,.649,-.054,.061,.414]}[idx]
    delta=np.asarray(old[:3])-old[3:]
    oldaz=np.rad2deg(np.arctan2(delta[0],-delta[1]))
    oldalt=np.rad2deg(np.arctan2(delta[2],np.linalg.norm(delta[:2])))
    outdict=dict(marks=[dict(id=k,target=[x,y],projection=pr.round(1).tolist(),miss=round(float(e),1)) for (k,x,y),pr,e in zip(src,out,residual)],
                 params=p.tolist(),initial=[oldaz,oldalt],deltaYaw=(p[0]-oldaz+180)%360-180,alternate=alt.tolist(),median=float(np.median(residual)),leaveOneOutYaw=[p[0]+dr.min(),p[0]+dr.max()],ribbonEnds=project(ends,p).round(1).tolist(),ribbonEndsAlternate=project(ends,alt).round(1).tolist())
    return outdict
if __name__=='__main__':
    report={}
    for k in [7,6,4,5]:
        o=run(k)
        report[str(k)]=o
        print(k,'start',np.round(o['initial'],1),'fit',np.round(o['params'],2),'median',round(o['median'],1),'LOO',np.round(o['leaveOneOutYaw'],1),'alt',np.round(o['alternate'][:2],1),'tips',o['ribbonEnds'],'alt tips',o['ribbonEndsAlternate'])
    (E/'cameras.json').write_text(json.dumps(report,indent=2),'utf8')
