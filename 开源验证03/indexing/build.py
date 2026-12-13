"""Build a local, read-only strategy catalogue with inline measurements and image previews."""
from pathlib import Path
import csv,base64,json,re,collections,hashlib,sys,os
I=Path(__file__).resolve().parent;D=I.parent
groups=dict(capture='采集与重建',perception='校色与观测',authoring='造型与贴图',transfer='拟合与转移',cad='CAD 交付',handoff='导出与交接',receipts='回执与依赖',runtime='网页交互',shell='透明与层次',picking='点穿与实例')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def output(n,rows):
 with (D/n).open('w',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
def freeze(tag):
 f=D/('freeze-'+tag+'.sha256')
 inp=[D/g/'findings.csv' for g in groups]
 out=''.join(sha(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in inp)
 if f.is_file():assert f.read_text('utf8')==out
 else:f.write_text(out,'utf8')
if len(sys.argv)>1:freeze(sys.argv[1])
features={x['id']:x['name'] for x in load(I/'features.csv')}
assert len(features)==169
raw=I/'old-repos.txt'
if not raw.exists():
 old=Path(D.parent/'private-input/agent_3d_oss_research_report_zh.md').read_text('utf-8-sig')
 raw.write_text('\n'.join(sorted(set(re.findall(r'github\.com/([\w.-]+/[\w.-]+)',old))))+'\n','utf8')
old=set(raw.read_text('utf8').lower().splitlines())
rows=[];direct=set();refs=set()
extra=dict(T01="A03 C03 C05 P12",T02="D06 H08 G08",U01="P07 P11 N11",U02="P07 E09 H08",U03="P07 P11",U04="P07 N11",X01="F06 I05 P08",X02="P07 P08 B04 E09",X03="C06 I06 P09",X04="A06 F08 G06")
for group in groups:
 f=D/group/'findings.csv'
 if not f.is_file():print('pending',group);continue
 for r in load(f):
  assert None not in r and all(r.values()) and len(r)==13 and r['url'].startswith('https://'),r
  hits=re.findall(r'github\.com/([\w.-]+/[\w.-]+)',r['url'])
  if hits:
   direct.add(hits[0].lower())
   note='旧报告有该仓库链接' if hits[0].lower() in old else '旧报告未检出该仓库链接'
  else:note='非直接仓库链接'
  for k,x in r.items():
   if x.startswith('-'):r[k]='参数 '+x
  assert not any(x.startswith(('=','@','+','-')) for x in r.values()),r
  r['related']=r['refs'] if r['id'] in extra else ''
  r['refs']=extra.get(r['id'],r['refs'])
  refs.update(r['refs'].split())
  r.update(group=group,features=' · '.join(k+' '+features[k] for k in r['refs'].split()),legacy_link=note)
  rows.append(r)
assert len(set(r['id'] for r in rows))==len(rows)
counts=collections.Counter(r['evidence'] for r in rows)
summary=dict(total=len(rows),counts=counts,unique_urls=len({r['url'] for r in rows}),unique_direct=len(direct),old=len(old),intersection=sorted(old&direct),delta=sorted(direct-old),feature_refs=len(refs),by_group={g:dict(collections.Counter(r['evidence'] for r in rows if r['group']==g)) for g in groups})
(I/'stats.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),'utf8')
print(len(rows),counts,summary['unique_urls'],len(direct),len(direct-old),len(refs))
output('策略索引.csv',rows)
output('特征反查.csv',[{'特征':k,'名称':v,'策略编号':' '.join(r['id'] for r in rows if k in r['refs'].split()) or '本批未挂接'} for k,v in features.items()])
images=[['data:image/png;base64,'+base64.b64encode((D/'shell/views'/f'{f}-{angle}.png').read_bytes()).decode() for f in ('blend-glass','blend-noDepth','mask-glass')] for angle in (0,28)]
graph=[]
raw=json.loads((D/'handoff/trial4/browser.json').read_text('utf8'))
def y(e):return 130-100*e/.002
for k in (1,7,13,19,25):graph.append(f'<text x="{50+27*(k-1)}" y="150" text-anchor="middle" fill="var(--text-2)" font-size="16">{k}</text>')
graph.append('<path stroke="var(--text-2)" stroke-dasharray="6 5" d="M45,80 H707"/><text x="50" y="73" font-size="15" fill="var(--text-2)">0.001</text>')
for n,col in [('keep','var(--brand-text)'),('keep24','var(--ok-text)')]:
 item=next(r for r in raw['rows'] if r['name']==n)
 pts=[(50+j*27,abs(x-goal)) for j,(x,goal) in enumerate(zip(item['max_x'],raw['expected']['max_x']))]
 coords=' '.join(f'{x},{y(err):.3f}' for x,err in pts)
 graph.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.4" points="{coords}"/>')
 graph.extend(f'<circle fill="{col}" cx="{x}" cy="{y(err):.3f}" r="4"><title>{n} · 第 {i+1} 帧 · {err:.7f}</title></circle>' for i,(x,err) in enumerate(pts))
html=(I/'page.html').read_text('utf8')
text=f"{len(rows)} 条策略，{counts['实跑']} 条实跑、{counts['源码']} 条源码核查、{counts['文档']} 条文档判读"
for k,val in {'CSS':(I/'ui.css').read_text('utf8'),'DATA':rows,'COUNTS':text,'GRAPH':''.join(graph),'IMAGES':images,'GROUPS':groups}.items():
 html=html.replace('@@'+k+'@@',val if type(val)==str else json.dumps(val,ensure_ascii=False).replace('</','<\\/'))
assert '@@' not in html
(D/'开源策略手册.html').write_text(html,'utf8')
