"""Replay the saved exit2 trials through the existing gate and probe Blender."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
data = here.parent / 'handoff' / 'exit2'
check = here.parent / 'skill/inspect-3d-handoff/scripts/check.py'
blender = here.parents[1] / 'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'
out = (here / sys.argv[1]).resolve()
assert out.parent == here
out.mkdir()

def save(name, info):
    path = out / name
    path.write_text(json.dumps(info, indent=2), encoding='utf8')
    return path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def brief(name, target):
    return save(name, dict(target=target, tests={'checked': {'eq': True}}))

rows = json.loads((data / 'result.json').read_text(encoding='utf8'))
ok = next(r for r in rows if r['name'] == 'ok')
assert ok['check'] and ok['status'] == 0
target = 'piece/local/4.5.5'
results = []
for bind in (False, True):
    # Reconstruct a single valid receipt from exit2/ok. Replay unchanged in every case.
    label = 'bound' if bind else 'shared'
    tag = target + ('/exit2-ok' if bind else '')
    base = brief(label + '-brief-ok.json', tag)
    receipt = save(label + '-receipt-ok.json',
                   dict(target=tag, brief_sha256=sha(base), artifact_sha256=ok['sha'],
                        exit=ok['status'], finished=ok['check'],
                        read={'checked': (data/'ok/checked.txt').read_text('ascii').strip() == 'yes'}))
    for row in rows:
        attempt = row['name']
        file = data / attempt / 'piece.glb'
        assert sha(file) == row['sha'] == ok['sha']
        assert (file.parent / 'checked.txt').exists() == row['check']
        spec = base
        if bind and attempt != 'ok':
            spec = brief(label + '-brief-' + attempt + '.json', target + '/exit2-' + attempt)
        cmd = [sys.executable, '-B', str(check), str(spec), str(receipt), str(file)]
        p = subprocess.run(cmd, capture_output=True, cwd=out)
        result = json.loads(p.stdout)
        results.append(dict(bind=bind, attempt=attempt, actual_exit=row['status'],
                            actual_checked=row['check'], command=cmd, gate_exit=p.returncode, **result))
        print(label, attempt, result['status'])
        assert p.returncode == (2 if bind and attempt != 'ok' else 0)
save('replay.json', dict(check_sha256=sha(check), source_sha256=sha(data/'result.json'), rows=results))

cmd = [str(blender), '-b', '--factory-startup', '--disable-autoexec', '-t', '2',
       '--python-exit-code', '17', '--python', str(here / 'paths.py'), '--', str(out)]
with (out / 'paths.log').open('wb') as log:
    p = subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
save('blender.json', dict(command=cmd, exit=p.returncode))
p.check_returncode()
paths = json.loads((out / 'paths.json').read_text(encoding='utf8'))
assert len(paths['rows']) == 24
for r in paths['rows']:
    if r['absolute']:
        print(r['mode'], r['packed'], r['local'], r['paths'])
