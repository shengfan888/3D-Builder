"""One stage, two referenced layers and two distinct texture dependencies."""
import json,shutil,sys,hashlib,os
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H/'.deps'))
from pxr import Usd,Sdf,UsdUtils
import tempfile
target=H/sys.argv[1]
assert target.parent.resolve()==H and not target.exists()
if 'ascii' in sys.argv: D=Path(tempfile.mkdtemp(prefix='usd-lab-'))
else: D=target;D.mkdir()
print('experiment',D,flush=True)
os.chdir(D)
def sha(name):return hashlib.sha256(Path(name).read_bytes()).hexdigest()
for k in ['red','green']:
 shutil.copyfile(H/'trial3'/(k+'.png'),k+'.png')
 layer=Usd.Stage.CreateNew(k+'.usda')
 p=layer.DefinePrim('/Panel','Xform')
 layer.SetDefaultPrim(p)
 p.CreateAttribute('testTexture',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath('./'+k+'.png'))
 layer.GetRootLayer().Save()
stage=Usd.Stage.CreateNew('master.usda')
p=stage.DefinePrim('/Piece','Xform');stage.SetDefaultPrim(p)
v=p.GetVariantSets().AddVariantSet('finish')
for k in ['red','green']:
 v.AddVariant(k);v.SetVariantSelection(k)
 with v.GetVariantEditContext():
  p.GetReferences().AddReference('./'+k+'.usda')
v.SetVariantSelection('red')
stage.GetRootLayer().Save()
def snap(k):
 s=Usd.Stage.Open(k+'.usda')
 p=s.GetPrimAtPath('/Piece')
 used=sorted(Path(l.realPath).name for l in s.GetUsedLayers() if l.realPath)
 tex=p.GetAttribute('testTexture').Get()
 layers,extras,missing=UsdUtils.ComputeAllDependencies(k+'.usda')
 return {'file':k,'sha':sha(k+'.usda'),'options':p.GetVariantSets().GetVariantSet('finish').GetVariantNames(),
         'active':str(tex.path) if tex else None,'texture_available':bool(tex and tex.resolvedPath),
         'used':used,'layers':sorted(Path(l.realPath).name for l in layers),'assets':sorted(Path(x).name for x in extras),'missing':sorted(Path(x).name for x in missing)}
base=snap('master')
stage.Flatten().Export('flat.usda')
flat=snap('flat')
Path('green.png').rename('hidden.png')
changed=snap('master')
v.SetVariantSelection('green')
stage.GetRootLayer().Save()
green=snap('master')
Path('hidden.png').rename('green.png')
v.SetVariantSelection('red');stage.GetRootLayer().Save()
results={'usd':Usd.GetVersion(),'original':base,'flat':flat,'missingInactive':changed,'missingActive':green,'restored':snap('master')}
print(json.dumps(results,indent=1));Path('summary.json').write_text(json.dumps(results,indent=2),'utf8')
if D!=target:shutil.copytree(D,target)
assert base==results['restored']
assert len(base['options'])==2 and not flat['options']
assert changed['sha']==base['sha'] and changed['texture_available'] and not green['texture_available']
