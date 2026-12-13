"""Offline replay. Output names are unique. Never update the reference files."""
import csv
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BIN = Path(os.environ.get('LAB_BLENDER', ROOT/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe')).resolve()
utc = lambda: datetime.now(timezone.utc)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None

def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')

def triangle_order_only(original, replay):
    """Allow only reordering complete indexed triangles within one primitive."""
    if not (original.is_file() and replay.is_file()):
        return None
    src, dst = bytearray(original.read_bytes()), replay.read_bytes()
    if len(src)!=len(dst) or len(src)<28 or src[:4]!=b'glTF':
        return None
    n = struct.unpack_from('<I',src,12)[0]
    base = 28+n
    if src[:base]!=dst[:base] or src[base-4:base]!=b'BIN\0':
        return None
    doc = json.loads(src[20:20+n])
    details = []
    for mesh in doc['meshes']:
        for j,pr in enumerate(mesh['primitives']):
            if pr.get('mode',4)!=4 or 'indices' not in pr:
                continue
            acc = doc['accessors'][pr['indices']]
            bv = doc['bufferViews'][acc['bufferView']]
            if (bv.get('buffer',0) or 'sparse' in acc or 'byteStride' in bv
                    or acc['type']!='SCALAR' or acc['count']%3):
                return None
            start = base+bv.get('byteOffset',0)+acc.get('byteOffset',0)
            stride = 3*{5121:1,5123:2,5125:4}[acc['componentType']]
            end = start+stride*(acc['count']//3)
            if src[start:end]==dst[start:end]:
                continue
            def tris(b):
                return sorted(bytes(b[i:i+stride]) for i in range(start,end,stride))
            if tris(src)!=tris(dst):
                return None
            details.append(dict(mesh=mesh.get('name'),primitive=j,triangles=acc['count']//3))
            src[start:end]=dst[start:end]
    return details if details and src==dst else None

def run():
    start = time.perf_counter()
    dest = HERE / utc().strftime('%Y%m%dT%H%M%S_%fZ')
    dest.mkdir()
    print(dest, flush=True)
    for sub in ('blenderlab', 'cad', 'geometry', 'tmp'):
        (dest/sub).mkdir()
    scripts = ['blenderlab/run.py','blenderlab/probe.py','blenderlab/materials.py','blenderlab/cross.py','cad/cad_test.py','cad/repeat.py','geometry/run.py']
    changes = {
        'blenderlab/cross.py': ("G=D.parent/'geometry'", "G=Path("+repr(str(ROOT/'geometry'))+")"),
        'geometry/run.py': ("str(ROOT / '.deps')", repr(str(ROOT/'geometry/.deps'))),
        'cad/cad_test.py': ("str(D/'.deps')",repr(str(ROOT/'cad/.deps')))
    }
    info = dict(utc=utc().isoformat(), python=sys.version, executable=sys.executable,
                blender=str(BIN), blender_sha256=sha(BIN), scripts={})
    if not BIN.is_file():
        raise FileNotFoundError('Set LAB_BLENDER to the installed executable.')
    for name in scripts:
        raw = (ROOT/name).read_text(encoding='utf8')
        if name in changes:
            old, new = changes[name]
            if raw.count(old) != 1:
                raise ValueError('Source paths changed in '+name)
            raw = raw.replace(old, new)
        (dest/name).write_text(raw, encoding='utf8')
        info['scripts'][name] = dict(source=sha(ROOT/name), staged=sha(dest/name), path_edit=changes.get(name))
    write(dest/'inputs.json',info)
    env = dict(os.environ, LAB_BLENDER=str(BIN), PYTHONDONTWRITEBYTECODE='1',
               TMP=str(dest/'tmp'),TEMP=str(dest/'tmp'),BLENDER_USER_RESOURCES=str(dest/'tmp/resources'))
    def branch(name, jobs):
        results = []
        for key, invocation in jobs:
            cmd = [sys.executable, '-B', '-S', *invocation]
            row = dict(step=key, cwd=str(dest/name), utc=utc().isoformat(), cmd=subprocess.list2cmdline(cmd))
            t0 = time.perf_counter()
            with (dest/(key+'.log')).open('wb') as f:
                f.write((row['cmd']+'\n').encode());f.flush()
                res = subprocess.run(cmd,cwd=dest/name,env=env,stdout=f,stderr=subprocess.STDOUT)
            row.update(seconds=round(time.perf_counter()-t0,3),exit=res.returncode)
            results.append(row)
            write(dest/(name+'_commands.json'),results)
            print(key,row['exit'],row['seconds'],flush=True)
            if row['exit']: break
        return results
    jobs = [('blenderlab',[('probes',['run.py']),('materials',['-c',"from run import run; run('materials',False,'materials.py',[])"]),('cross',['-c',"from run import run; run('cross',False,'cross.py',[])"])]),
            ('cad',[('cad_test',['cad_test.py']),('cache',['repeat.py'])])]
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [pool.submit(branch,*task) for task in jobs]
        commands = [row for f in pending for row in f.result()]
    rowcounts = {'blenderlab/out/'+k+'.csv':n for k,n in dict(export_jobs=8,roundtrip=8,controls=7,geometry_cross=102,blender_decimation=14).items()}
    rowcounts.update({'cad/out/cad.csv':27,'cad/out/cache_repeat.csv':4,
                      'blenderlab/out/materials/patterns.csv':3,'blenderlab/out/materials/transparency.csv':3})
    records = []
    for name,n in rowcounts.items():
        def data(folder):
            if not (folder/name).is_file():return []
            with (folder/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
        ref, got = data(ROOT), data(dest)
        records.append(dict(file=name, expected=n, reference=len(ref), replay=len(got),
                            same=(n==len(ref)==len(got) and ref==got)))
    for name in ['blenderlab/out/before_save.json','blenderlab/out/reopened.json','blenderlab/out/materials/samples.json','cad/out/source.json']:
        def j(folder):
            path=folder/name
            return json.loads(path.read_text(encoding='utf8')) if path.is_file() else None
        ref, got=j(ROOT),j(dest)
        records.append(dict(file=name, same=bool(ref and ref==got)))
    hashes=[]
    for folder in ['blenderlab/out','cad/out']:
        def glbs(root):return {p.relative_to(root).as_posix() for p in (root/folder).rglob('*.glb')}
        for name in sorted(glbs(ROOT)|glbs(dest)):
            ref,got=sha(ROOT/name),sha(dest/name)
            equal=bool(ref and ref==got)
            order=None if equal else triangle_order_only(ROOT/name,dest/name)
            hashes.append(dict(file=name,reference=ref,replay=got,same=equal,triangle_order_only=order))
    write(dest/'glb_hashes.json',hashes)
    checks = dict(steps=len(commands),tables=records,glbs=len(hashes),same_glbs=sum(r['same'] for r in hashes),
                  seconds=round(time.perf_counter()-start,3),finished_utc=utc().isoformat())
    checks['byte_identical']=checks['same_glbs']==checks['glbs']==45
    checks['reordered_glbs']=sum(bool(x['triangle_order_only']) for x in hashes)
    checks['pass']=len(commands)==5 and all(not x['exit'] for x in commands) and all(r['same'] for r in records) and checks['same_glbs']+checks['reordered_glbs']==checks['glbs']==45
    write(dest/'comparison.json',checks)
    print(json.dumps(checks,ensure_ascii=False,indent=2))
    return 0 if checks['pass'] else 1

if __name__=='__main__':
    sys.exit(run())
