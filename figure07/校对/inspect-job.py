from pathlib import Path
import sys,uuid
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from job import check_environment,copy,ORDER,Box,hashfile,read,require
check_environment()
src=HERE.parent/'交付/Figures07.glb'
require(hashfile(src)==read(ORDER/'d01/seal.json')['files']['figures.glb'],'unexpected source')
job=ORDER/'review'/('inspect-'+uuid.uuid4().hex[:10])
print(job,flush=True)
with Box(job) as b:
    copy(HERE/'check-assembly.py',b.ro/'check-assembly.py')
    copy(src,b.ro/'Figures07.glb')
    try:tok=b.blender('check-assembly.py')
    except Exception:
        if (b.work/'diagnostic.txt').is_file():print((b.work/'diagnostic.txt').read_text('utf8'))
        raise
require(tok['appcontainer'] and tok['exit']==0,'invalid run')
out=b.work/'assembly.json'
copy(out,HERE/'evidence/assembly.json')
print(read(out)['intersections'])
