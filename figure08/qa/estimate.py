"""Triangulate prominent corners, evaluating residuals against the frozen 4-view pose estimates."""
from pathlib import Path
import numpy as np,json
root=Path(__file__).resolve().parents[1]
cameras=json.loads((root/'angles.json').read_text('utf8'))
def basis(p):
    a,b=np.deg2rad(p[:2])
    f=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)])
    r=np.array([np.cos(a),np.sin(a),0.]);u=np.cross(f,r)
    return r,u,f
def project(P,p):
    r,u,f=basis(p)
    offset=np.asarray(P)-[0,0,400]
    return p[4:6]+ np.column_stack((offset@r,-offset@u))*p[3]/(1-(offset@f)[:,None]/p[2])
def estimate(marks):
    A=[];B=[]
    for key,(x,y,w) in marks.items():
        p=cameras[str(key)]
        r,u,f=basis(p)
        for axis,d in [(r,x-p[4]),(-u,y-p[5])]:
            A.append((axis*p[3]+f*d/p[2])*w)
            B.append(d*w)
    q=np.linalg.lstsq(A,B,rcond=None)[0]+[0,0,400]
    return q
control={
    'long-L':{7:(107,951,1.6),4:(729,1233,1.2),6:(483,925,.34)},
    'short-L':{7:(120,905,1.6),4:(674,1136,.86),6:(471,856,.26)},
    'long-R':{7:(862,842,1.35),6:(1018,1004,1.3),4:(185,866,1),5:(77,1112,1.05)},
    'short-R':{7:(782,783,.3),6:(984,930,1.3),4:(198,829,1),5:(119,1030,1.05)},
    'right-out':{7:(855,695,1.5),6:(825,768,1.5),5:(143,740,.82)},
    'right-in':{7:(692,644,1),6:(596,695,1.2),5:(405,675,.53)},
    'left-out':{7:(154,691,1.5),4:(776,698,.72),5:(781,767,.75)},
    'left-low':{7:(227,856,1.4),4:(755,913,.93),5:(768,886,.82)},
    'left-in':{7:(343,738,1.5),4:(621,803,.5),5:(666,796,.63)},
    'knee':{7:(565,660,1),6:(353,687,1)},
    'shoe':{7:(602,846,1),4:(465,845,.92),5:(452,919,1)},
}
if __name__=='__main__':
    for name,marks in control.items():
        v=estimate(marks)
        print(name,v.round(0),{i:project([v],cameras[str(i)])[0].round().astype(int).tolist() for i in (7,6,4,5)})
