"""No system configuration edits. Isolated temporary copies for Unicode and path controls."""
import sys,os,tempfile,subprocess,json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H/'.deps'))
if len(sys.argv)>1 and sys.argv[1]=='worker':
 from pxr import Usd,UsdUtils,Sdf
 if len(sys.argv)>2:os.chdir(sys.argv[2])
 st=Usd.Stage.CreateNew('t.usda');st.DefinePrim('/Root');st.GetRootLayer().Save()
 print(Usd.GetVersion())
 raise SystemExit
D=H/sys.argv[1]
assert D.parent.resolve()==H and not D.exists()
D.mkdir()
out={}
with tempfile.TemporaryDirectory(prefix='usd-stage-') as tmp:
 base=Path(tmp)
 for start in ['cwd','chdir']:
  for label in ['asset','资产','开源验证03','资产副本']:
   x=base/(start+label);x.mkdir()
   res=subprocess.run([sys.executable,'-B',__file__,'worker',*([str(x)] if start=='chdir' else [])],cwd=x if start=='cwd' else base,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   out[start+label]={'exit':res.returncode,'result':res.stdout.decode('utf8',errors='replace'),'wrote':(x/'t.usda').is_file()}
 from pxr import Usd,UsdUtils,Sdf
 a=base/'author';b=base/'new_destination';a.mkdir();b.mkdir()
 for k in ['master.usda','red.usda','green.usda','red.png','green.png']:
  shutil.copyfile(H/'usd2'/k,a/k)
 s=Usd.Stage.Open(str(a/'master.usda'))
 flat=s.Flatten()
 flat.Export(str(a/'flat.usda'))
 def map_known(p):
  if Path(p).resolve()==(a/'red.png').resolve():return './red.png'
  return p
 UsdUtils.ModifyAssetPaths(flat,map_known)
 flat.Export(str(a/'rel.usda'))
 for n in ['red.png','flat.usda','rel.usda']:shutil.copyfile(a/n,b/n)
 def read(n):
  st=Usd.Stage.Open(str(b/n))
  path=st.GetPrimAtPath('/Piece').GetAttribute('testTexture').Get()
  loc=Path(path.resolvedPath) if path.resolvedPath else None
  return {'authored':path.path,'exists':bool(loc and loc.is_file()),'in_bundle':bool(loc and loc.parent.resolve()==b.resolve()),'sha':hashlib.sha256(loc.read_bytes()).hexdigest() if loc else None}
 out['connected']={n:read(n) for n in ['flat.usda','rel.usda']}
 (a/'red.png').rename(a/'hidden.png')
 out['isolated']={n:read(n) for n in ['flat.usda','rel.usda']}
 shutil.copytree(b,D/'bundle')
print(json.dumps(out,ensure_ascii=False,indent=2))
(D/'result.json').write_text(json.dumps(out,indent=2),'utf8')
assert not out['isolated']['flat.usda']['exists'] and out['isolated']['rel.usda']['in_bundle']
