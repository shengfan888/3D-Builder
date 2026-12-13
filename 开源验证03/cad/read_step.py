"""Read back actual numbered STEP subfaces via OCCT XDE, with both import options."""
from pathlib import Path
import sys,os,csv,json
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root/'.deps'),str(root.parents[1]/'cad/.deps')]
from OCP.TDF import TDF_ChildIterator
from OCP.TDataStd import TDataStd_Name
from OCP.Interface import Interface_Static
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_ShapeTool
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.IFSelect import IFSelect_RetDone

os.chdir(Path(sys.argv[1]).resolve())
catalog = json.loads(Path('zones.json').read_text())
expected = {z['name']:z['z_bounds_mm'] for z in catalog['zones']}
rows = []
for name in ('plain','xde','subnames'):
    for flag in (0,1):
        reader = STEPCAFControl_Reader()
        assert Interface_Static.SetIVal_s('read.stepcaf.subshapes.name',flag)
        reader.SetNameMode(True)
        reader.SetColorMode(True)
        assert reader.ReadFile(name+'.step')==IFSelect_RetDone
        doc = TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
        assert reader.Transfer(doc)
        labels = TDF_ChildIterator(doc.Main(),True)
        product = 0
        hits = []
        while labels.More():
            lab = labels.Value()
            if lab.IsAttribute(TDataStd_Name.GetID_s()):
                value = TDataStd_Name()
                assert lab.FindAttribute(TDataStd_Name.GetID_s(),value)
                key = value.Get().ToExtString()
                product += int(key==catalog['id'])
                if key in expected:
                    face = XCAFDoc_ShapeTool.GetShape_s(lab)
                    assert not face.IsNull() and face.ShapeType()==TopAbs_FACE
                    box = Bnd_Box()
                    BRepBndLib.AddOptimal_s(face,box,False,False)
                    assert max(abs(x-y) for x,y in zip([box.GetZMin(),box.GetZMax()],expected[key]))<1e-5
                    hits.append(key)
            labels.Next()
        assert len(hits)==len(set(hits))
        rows.append(dict(src=name,read_subnames=flag,product=product,names=len(hits),
                         face_bounds_verified=' '.join(sorted(hits))))
with Path('native.csv').open('w',encoding='utf-8',newline='') as fp:
    writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
