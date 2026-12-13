"""Run with python -B -S run.py out. Use a fresh output folder for every replay."""
from pathlib import Path
import csv, json, math, os, struct, subprocess, sys

root = Path(__file__).resolve().parent
out = (root / sys.argv[1]).resolve()
assert out.parent == root
out.mkdir()

def table(name, rows):
    with (out/name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

# True section center (0,0) radius 10, wrong candidate (-10,0) radius 20.
arc = []
for deg in [i/2 for i in range(-10, 11)] + [90]:
    a = math.radians(deg)
    x, y = 10*math.cos(a)+10, 10*math.sin(a)
    d = abs(math.hypot(x,y)-20)
    n = abs(math.degrees(math.atan2(y,x)-a))
    arc.append(dict(sample='holdout' if deg == 90 else 'visible', angle_deg=deg,
        radial_error_mm=round(d, 9), normal_error_deg=round(n, 9), accepted=int(d<=.02 and n<=3)))
table('arc.csv', arc)
assert [a['accepted'] for a in arc] == [1]*21+[0]

blender = os.environ.get('BLENDER_BIN',str(root.parents[1]/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
env = os.environ.copy()
env.update(TEMP=str(out), TMP=str(out), PYTHONDONTWRITEBYTECODE='1', BLENDER_USER_CONFIG=str(out/'cfg'),
           BLENDER_USER_SCRIPTS=str(out/'scripts'))
with (out/'blender.log').open('wb') as f:
    subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec', '-t', '2',
        '--python-exit-code', '1', '-P', str(root/'uv.py'), '--', str(out)],
        cwd=out, env=env, stdout=f, stderr=subprocess.STDOUT, check=True)

def read_glb(case):
    raw = (out/(case+'.glb')).read_bytes()
    n = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    def values(i):
        a = doc['accessors'][i]
        b = doc['bufferViews'][a['bufferView']]
        fmt = '<'+{'SCALAR':'1','VEC2':'2','VEC3':'3'}[a['type']]+{5126:'f',5123:'H',5125:'I'}[a['componentType']]
        base = 28+n+b.get('byteOffset', 0)+a.get('byteOffset', 0)
        stride = b.get('byteStride', struct.calcsize(fmt))
        return [struct.unpack_from(fmt, raw, base+j*stride) for j in range(a['count'])]
    for node in doc['nodes']:
        assert not (set(node) & {'matrix','translation','rotation','scale'})
        [p] = doc['meshes'][node['mesh']]['primitives']
        xy, uv = [values(p['attributes'][key]) for key in ('POSITION', 'TEXCOORD_0')]
        for (i,) in values(p['indices']):
            yield xy[i], uv[i]

rows = []
for case in ('near','shift','split'):
    data = list(read_glb(case))
    assert len(data)==24
    for top, height in enumerate((.2 if case=='near' else .6, .8)):
        errors, cross = [], 0
        for (x,h,minus_y), (u,v) in data:
            if abs(h*1000-height) > 1e-5:
                continue
            # glTF positions are Y-up, UV vertical coordinate inverted vs Blender.
            expected_u = .95-17.5*x if top else .05+17.5*x
            errors.append(max(abs(u-expected_u),abs(v-(.95+45*minus_y))))
            cross += int((u>.5)!=bool(top))
        assert len(errors)==12
        rows.append(dict(case=case,side='top' if top else 'bottom',height_mm=height,
            corners=len(errors), wrong_island=cross, wrong_uv=sum(e>1e-5 for e in errors),
            max_uv_error=round(max(errors),9)))
table('uv.csv', rows)
print(rows)
assert [r['wrong_uv'] for r in rows]==[0,0,12,0,0,0]
assert [r['wrong_island'] for r in rows]==[0,0,12,0,0,0]
