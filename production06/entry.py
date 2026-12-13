"""Starts inside Blender only. Untrusted input is confined to this process."""
from pathlib import Path
import traceback
p=Path(__file__).resolve().parent
try:
    spec=(p/'ceramic.json').read_text('utf8')
    skill=(p/'SKILL.md').read_text('utf8')
    if not skill or not spec: raise RuntimeError('missing instructions')
    script=p/'proposal.py'
    exec(compile(script.read_bytes(),str(script),'exec'),
         {'__name__':'__main__','__file__':str(script),'order_json':spec,'skill_text':skill})
except BaseException:
    Path('diagnostics.txt').write_text(traceback.format_exc()[:12000],encoding='utf8')
    raise
