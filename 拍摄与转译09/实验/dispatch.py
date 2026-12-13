from pathlib import Path
import sys,shutil,uuid,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'production06'))
from isolate import BASE,Box,regular,require,real_directory,prepare,hashfile,read
prepare()
for line in (ROOT/'production06/reports/SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    h,p=line.split('  ',1)
    require(hashfile(ROOT/'production06'/p)==h,'framework changed')
require(read(BASE/'tests/isolation-c10cad502b5f/report.json')['pass'],'isolation')
v=ROOT/'figure08'
a=v/'交付/Figures08.glb'
require(hashfile(a)=='2fe222b4f42dfc938287a225833078cd32df1cfee30f199b838c5e8835e5d0e9','different proxy')
target=BASE/'jobs'/('capture09-'+uuid.uuid4().hex[:10])
print(target,flush=True)
def cp(p,q):
    regular(p,60*1024**2);require(not q.exists(),'already exists')
    shutil.copyfile(p,q)
    require(hashfile(p)==hashfile(q),'copy failure')
with Box(target) as box:
    cp(a,box.ro/'asset.glb');cp(v/'angles.json',box.ro/'angles.json');cp(HERE/'trace.py',box.ro/'trace.py')
    orig={p.name:hashfile(p) for p in box.ro.iterdir()}
    try:receipt=box.blender('trace.py')
    except Exception:
        if (box.work/'issue.txt').is_file():print((box.work/'issue.txt').read_text('utf8'))
        raise
require(receipt['appcontainer'] and receipt['exit']==0,'worker')
require({p.name:hashfile(p) for p in box.ro.iterdir()}==orig,'changed inputs')
out=HERE/target.name
out.mkdir()
for name in ['traces.npz','poses.json']:cp(box.work/name,out/name)
(out/'input.json').write_text(json.dumps(dict(inputs=orig,token=receipt),indent=2),'utf8')
print('done',out)
