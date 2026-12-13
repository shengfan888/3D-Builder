"""Parametric Open Cascade BRep -> STEP -> mesh -> GLB, same 398 probes as group G."""
from pathlib import Path
import os,sys,json,math,csv
D=Path(__file__).resolve().parent
out=D/'out';out.mkdir(exist_ok=True)
sys.path[:0]=[str(D/'.deps'),str(D.parent/'geometry')]
import run as g
import OCP
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.StlAPI import StlAPI_Writer
from OCP.STEPControl import STEPControl_Writer,STEPControl_Reader,STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepCheck import BRepCheck_Analyzer
def box(x,y,z,w,b,h): return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),w,b,h).Shape()
def build():
    p=box(-30,-18,-2,60,36,4)
    for x,y,r in g.BORES:
        tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,-3),gp_Dir(0,0,1)),r,6).Shape()
        p=BRepAlgoAPI_Cut(p,tool).Shape()
    for y,w,d in g.GROOVES:
        p=BRepAlgoAPI_Cut(p,box(-18,y-w/2,2-d,36,w,2*d)).Shape()
    return BRepAlgoAPI_Fuse(p,box(-13,-10-.14,1.9,26,.28,1)).Shape()
def volume(p):
    gp=GProp_GProps()
    BRepGProp.VolumeProperties_s(p,gp)
    return gp.Mass()
def roundtrip(p):
    f=str(out/'master.step')
    w=STEPControl_Writer()
    assert w.Transfer(p,STEPControl_AsIs)==IFSelect_RetDone
    assert w.Write(f)==IFSelect_RetDone
    r=STEPControl_Reader()
    assert r.ReadFile(f)==IFSelect_RetDone and r.TransferRoots()
    return r.OneShape()
def test(p,name,lin,ang,clean=True):
    if clean:BRepTools.Clean_s(p)
    mesher=BRepMesh_IncrementalMesh(p,lin,False,ang,False)
    if not mesher.IsDone():raise ValueError('mesh failed')
    stl=out/(name+'.stl')
    sw=StlAPI_Writer()
    assert sw.Write(p,str(stl))
    mesh=g.tm.load_mesh(stl,process=True)
    glb=out/(name+'.glb')
    g.tm.Trimesh(mesh.vertices/1000,mesh.faces,process=False).export(glb)
    read=g.tm.load_mesh(glb,process=False)
    read=g.tm.Trimesh(read.vertices*1000,read.faces,process=False)
    result,_=g.measure(name,read,base)
    return dict(name=name,lin_mm=lin,angle_rad=ang,fresh=clean,bytes=glb.stat().st_size,sha256=g.digest(glb),**result)
if __name__=='__main__':
    base=g.tri(g.shape())
    print('OCP module',OCP.__version__)
    part=build()
    back=roundtrip(part)
    vtarget=60*36*4-4*math.pi*(1+.3**2)-36*(2*.8+.7*.3+.24*.10)+26*.28*.9
    obs=dict(version=OCP.__version__,analytical_mm3=vtarget,volume_mm3=volume(part),step_mm3=volume(back),valid_before=BRepCheck_Analyzer(part).IsValid(),valid_step=BRepCheck_Analyzer(back).IsValid())
    print(obs)
    (out/'source.json').write_text(json.dumps(obs,indent=2),encoding='utf8')
    assert obs['valid_before'] and obs['valid_step'] and abs(obs['step_mm3']-vtarget)<1e-5
    rows=[]
    for prefix,p in [('direct',part),('step',back)]:
        for lin in [.005,.05,.20]:
            for angle in [.25,.7,1.5,2.5]:
                name=('%s_L%g_A%g'%(prefix,lin,angle)).replace('.','p')
                rows.append(test(p,name,lin,angle))
    rows.append(test(back,'fresh_fine',.005,.25))
    rows.append(test(back,'reuse_coarse',.2,2.5,False))
    rows.append(test(back,'fresh_coarse',.2,2.5))
    print(json.dumps(rows))
    with (out/'cad.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
