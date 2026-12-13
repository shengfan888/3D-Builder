import csv,json
from pathlib import Path
I=Path(__file__).resolve().parent;D=I.parent
def load(name):
 return list(csv.DictReader((D/'perception/results'/name).open(encoding='utf-8-sig')))
rows=load('cases.csv');routes=load('routes.csv')
a=next(r for r in rows if r['条件']=='改色偏机' and r['校准来源']=='物体自身')
b=next(r for r in rows if r['条件']=='改色偏机' and r['校准来源']=='独立色卡')
q=next(r for r in rows if '另受' in r['条件'] and r['校准来源']=='独立色卡')
m={}
for t in [.005,.01,.02]:
 m[str(t)]={'self_hides_edit':float(a['物体对原色误差'])<t,'card_sees_edit':float(b['物体对原色误差'])>t,'same_chart_would_pass':float(q['同卡留出误差'])<t,'nearby_blocks':float(q['物旁独立留出误差'])>t}
x=json.loads((D/'shell/results.json').read_text())
ss=next(v for v in x.values() if isinstance(v,list) and len(v)==18)
tints={r['image']:[r['ring'],r['holes'],r['tintError']] for r in ss if any(name in r['image'] for name in ['blend-noDepth','mask-glass','blend-glass'])}
out={'simulated_tolerance':m,'linear_control_min_error':min(float(r['与线性矩阵差']) for r in routes),'mask_check':tints}
print(out)
(I/'color_cross.json').write_text(json.dumps(out,indent=1),'utf8')
