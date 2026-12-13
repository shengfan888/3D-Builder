"""核对本批设计材料和历史读数。只读前批数据，不执行生产。"""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,re
I=Path(__file__).resolve().parent
D=I.parent;W=D.parent;P=W/'开源验证03'
def read(p):return p.read_text(encoding='utf-8-sig')
def get(p):return json.loads(read(p))
def rows(p):return list(csv.DictReader(read(p).splitlines()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):(I/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
out=[]
for r in rows(I/'判定用例.csv'):
    assert None not in r and None not in r.values()
    need,reported_ok,reported_bad,invalid=[set(r[x].split()) for x in ('适用必需项','记录通过','记录不符','证据无效')]
    invalid |= reported_ok & reported_bad
    fail=(need & reported_bad)-invalid
    miss=need-((reported_ok|reported_bad)-invalid)
    status='待修' if fail else ('待证' if (miss or not need) else '可交付')
    assert status==r['预期判定'],(r,status)
    assert r['下一步']
    out.append(dict(id=r['用例'],status=status,missing=sorted(miss),fail=sorted(fail)))
assert [o['id'] for o in out]==['D%02d'%i for i in range(1,37)]
cnt=dict(Counter(o['status'] for o in out))
assert cnt=={'可交付':6,'待修':11,'待证':19}
write('判定输出.json',out)
proof={}
def proofcase(label,value,expected):
    assert value==expected,(label,value,expected)
    proof[label]=value
proofcase('外显特征和策略条目数',[len(rows(W/'固体外显研究/framework/features.csv')),len(rows(P/'策略索引.csv'))],[169,92])
proofcase('图4至7宽高',[[int(r['width']),int(r['height'])] for r in rows(W/'vision/results/inputs.csv')[3:]],[[1080,1440]]*4)
reg=[r for r in rows(W/'vision/results/registration.csv') if r['reference']=='7' and r['model']=='independent_xy']
proofcase('三个裁图对原图7的形变百分比',[round(float(r['stretch_pct']),2) for r in reg],[5.10,54.27,33.34])
cap=[r for r in rows(P/'capture/results/matrix.csv') if r['ratio']=='0.8' and r['minimum']=='15' and r['region'] in ('全图','框外')]
proofcase('全图和去粗主体后误差及右下点数',[[round(float(r['px']),3),int(r['corner_points']),int(r['points'])] for r in cap],[[.576,34,36],[.301,37,37]])
m=[int(r['pass_probe']) for r in rows(P/'authoring/out/morph.csv') if r['variant']=='rebuild_twist']
proofcase('扭转试件形变',[sum(m[:3]),sum(m[3:]),len(m)],[3,0,7])
sr=get(P/'shell/results.json')['rows']
for what,err in [('blend-glass',130),('blend-noDepth',109),('mask-glass',0)]:
    subset=[r for r in sr if r['image'].startswith('views/'+what+'-')]
    proofcase(what,sorted([[r['angle'],r['ring'],r['tintError']]for r in subset]),[[t,0 if what=='blend-glass' else 4,err]for t in (0,28)])
a=[h for p in get(P/'picking/results.json')['repack'] for f in p['after'] for h in f['hits']]
proofcase('再打包后射线总数和已命中数与保留实例键数',[len(a),sum(r['material']=='Paint' for r in a),sum(r['id'] is not None for r in a)],[8,8,0])
c=[r for r in rows(P/'cad/out/browser.csv') if r['lod']=='coarse']
proofcase('粗网格拾取总数和两种认领成功数',[len(c),sum(int(r['fixed_ok']) for r in c),sum(int(r['remapped_ok']) for r in c)],[9,3,9])
g=get(P/'handoff/upstream1/rows.json')
proofcase('结构与交付对照',[len(g),sum(r.get('gate') is True for r in g),sum(r.get('gate') is True and not r['browser_task'] for r in g),sum(r['exit']==17 for r in g),sum(r['exit']==17 and r['browser_task'] for r in g)],[30,25,15,5,4])
u=get(P/'receipts/out/replay.json')['rows']
proofcase('回执两组成功数',[sum(r['status']=='PASS' for r in u if r['bind']==b) for b in (False,True)],[4,1])
write('依据复算.json',proof)
files=list(D.glob('*.md'))+list((D/'评审').glob('*.md'))
links=[];deferred=[]
for item in files:
    s=read(item)
    for ref in re.findall(r'\]\(([^)]+)\)',s):
        assert not ref.startswith('http')
        p=(item.parent/ref.split('#')[0]).resolve()
        assert p.is_relative_to(W)
        if not p.exists():deferred.append(ref)
        else:links.append([str(item.relative_to(D)),ref])
    assert s.count(chr(96)*3)%2==0
    assert '\ufffd' not in s and not re.search(r'\bTODO\b|\bFIXME\b',s)
    cols=0
    for line in s.splitlines():
        if line.startswith('|'):
            if not cols:cols=line.count('|')
            assert line.count('|')==cols,(item.name,line)
        else:cols=0
for name in ['01-生产流程.md','03-四案走查.md']:
    s=read(D/name)
    assert re.findall(r'^\| S(\d)',s,re.M)==list('12345')*(4 if name.startswith('03') else 1)
k=read(D/'03-四案走查.md')
assert re.findall(r'^## K(\d)',k,re.M)==list('1234')
assert re.findall(r'^\| (\d\d)　',read(D/'04-ABC裁决.md'),re.M)==[f'{i:02}' for i in range(1,12)]
assert all((D/'评审'/f'{x}-{v}.md').is_file() for x in 'ABC' for v in ['初案','交叉质询'])
if (D/'任务单.txt').is_file():
    assert read(D/'任务单.txt').strip()==read(D/'02-任务单与恢复.md').split(chr(96)*3+'text\n')[1].split(chr(96)*3)[0].strip()
stats=dict(scenario_rows=len(out),status=cnt,prior_checks=len(proof),chapters=len(files),references=len(links),missing=deferred)
print(json.dumps(stats,ensure_ascii=False));write('本地链接.json',links);write('规则校对.json',stats)
assert not deferred
