from pathlib import Path
import sys,uuid
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from job import check_environment,copy,ORDER,Box,hashfile,read,require
check_environment()
import re
name=sys.argv[1]
require(re.fullmatch('[a-z0-9-]{1,35}',name),'job id')
src=ORDER/name/'sealed/figures.glb'
require(hashfile(src)==read(ORDER/name/'seal.json')['files']['figures.glb'],'unexpected source')
job=ORDER/'review'/('inspect-'+uuid.uuid4().hex[:10])
print(job,flush=True)
with Box(job) as b:
    copy(HERE/'geometry.py',b.ro/'geometry.py')
    copy(src,b.ro/'full.glb')
    try:tok=b.blender('geometry.py')
    except Exception:
        if (b.work/'diagnostic.txt').is_file():print((b.work/'diagnostic.txt').read_text('utf8'))
        raise
require(tok['appcontainer'] and tok['exit']==0,'invalid run')
out=b.work/'assembly.json'
copy(out,HERE.parent/'evidence'/(name+'-assembly.json'))
print(read(out)['intersections'],read(out)['detailSupport'])
