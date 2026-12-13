"""Same analytic solid, with and without an XDE product name and per-face colour."""
from pathlib import Path
import sys,os,json
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root/'.deps'),str(root.parents[1]/'cad/.deps')]
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepGProp import BRepGProp
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as String
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
os.chdir(out)
solid = BRepPrimAPI_MakeCylinder(10,15).Shape()
plain = STEPControl_Writer()
assert plain.Transfer(solid,STEPControl_AsIs)==IFSelect_RetDone
assert plain.Write('plain.step')==IFSelect_RetDone

doc = TDocStd_Document(String('MDTV-XCAF'))
shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
part = shapes.AddShape(solid,False)
TDataStd_Name.Set_s(part,String('Cap-F71'))
explorer = TopExp_Explorer(solid,TopAbs_FACE)
seen = []
zones = []
while explorer.More():
    face = explorer.Current()
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face,props)
    z = props.CentreOfMass().Z()
    label = shapes.AddSubShape(part,face)
    assert not label.IsNull()
    role,rgb = ('top',(1.,0.,0.)) if z>14 else ('bottom',(0.,0.,1.)) if z<1 else ('side',(0.,1.,0.))
    colors.SetColor(label,Quantity_Color(*rgb,Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    TDataStd_Name.Set_s(label,String('zone-'+role))
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(face,box,False,False)
    zones.append(dict(name='zone-'+role,z_bounds_mm=[box.GetZMin(),box.GetZMax()]))
    seen.append(role)
    explorer.Next()
assert sorted(seen)==['bottom','side','top']
Path('zones.json').write_text(json.dumps(dict(id='Cap-F71',zones=zones),indent=2),encoding='utf-8')
for flag,path in [(0,'xde.step'),(1,'subnames.step')]:
    rich = STEPCAFControl_Writer()
    assert Interface_Static.SetIVal_s('write.stepcaf.subshapes.name',flag)
    rich.SetNameMode(True)
    rich.SetColorMode(True)
    assert rich.Transfer(doc,STEPControl_AsIs)
    assert rich.Write(path)==IFSelect_RetDone
for file in ('plain.step','xde.step','subnames.step'):
    s = Path(file).read_text(encoding='ascii')
    print(file,'Cap-F71' in s,'zone_names',s.count('zone-'),'styled_items',s.count('STYLED_ITEM('))
