"""Regenerate the offline research desk with the standard library."""
from pathlib import Path
import csv, json, re
R=Path(__file__).resolve().parent
def rows(p):
    with (R/p).open('r',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,data):
    with (R/p).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def clean(t):
    return t.strip().replace('；','。').replace(';','。')
root=R/'framework'
feat=rows('framework/features.csv')
ft={f['id']:f for f in feat}
assert len(ft)==len(feat)
entries={}
for key,prefix,count in [('scenes','S',86),('objects','O',75),('changes','C',69)]:
    items=rows(key+'/'+key+'.csv')
    assert len(items)==count
    for i,r in enumerate(items,1):
        assert r['id']==f'{prefix}{i:02d}' and all(r.values())
        entries[r['id']]={k:clean(v) for k,v in r.items()}
routes={}
for line in (root/'routes.txt').read_text('utf-8').splitlines():
    if not line.strip():continue
    code,*fields=line.split()
    assert code in entries and code not in routes and len(fields)>=2 and set(fields)<=ft.keys(),line
    routes[code]=fields
assert set(entries)==set(routes)
for k in entries:entries[k]['fields']=routes[k]
cases=[]
for line in (root/'cases.txt').read_text('utf8').splitlines():
    if not line.strip() or line.startswith('#'):continue
    title,keys,focus,*body=map(clean,line.split('|'))
    assert len(body)==5 and set(keys.split())<=entries.keys() and set(focus.split())<=ft.keys()
    cases.append(dict(title=title,keys=keys.split(),focus=focus.split(),body=body))
purpose={
 '单张图片理解':'A01 A05 A09 B01 Q05',
 '文字创作':'Q02 Q04 A09 E10',
 '网页商品展示':'P03 P07 P09 P11',
 '可旋转近看':'A11 C01 D06 P06',
 '互动配置':'E09 N06 P08 P09',
 '场景搭建与漫游':'A03 F01 F03 F10',
 '动态变化':'N01 N06 N11 N12',
 '图文与仪表':'L01 L02 L06 L09',
 '按尺寸核对':'A03 C02 P12',
 '真实性与复原':'B04 M08 A11 P12'
}
for p,s in purpose.items():assert set(s.split())<=ft.keys()
special={
'辨识重点与层级':'B02 C12 Q01 Q03',
'色彩、灯光与显示':'G01 G03 I01 P05',
'纹样、印刷与帧间稳定':'H01 H08 H11',
'反光、滤镜与内部透光':'I11 I13 G07',
'图码和可检索文字':'L05 L11 L09',
'定向回路与合成图案':'D10 Q08 Q09',
'双目、分视区与焦面':'L10 A12 A11',
'辅助通道与取层':'P13 A04 P05',
'材质推断与成像干扰':'J08 N10 P02',
'随机批量与未见条件':'P14 P15 B04',
'检测能力与误差界':'P10 P11 P12'}
write('framework/special.csv',[dict(topic=k,feature_ids=v) for k,v in special.items()])
assert {x for arr in [*routes.values(),*[s.split() for s in list(special.values())+list(purpose.values())],*[c['focus'] for c in cases]] for x in arr}==set(ft)
routeRows=[{'key':('变化.' if c.startswith('C') else ('物体.' if c.startswith('O') else '场景.'))+c,'title':v['name'],'feature_ids':' '.join(v['fields']),'first_check':v['tests']} for c,v in entries.items()]
write('framework/routes.csv',routeRows)
write('framework/examples.csv',[dict(title=c['title'],entry=' '.join(c['keys']),feature_ids=' '.join(c['focus']),observed=c['body'][0],alternative=c['body'][1],representation=c['body'][2],test=c['body'][3],limits=c['body'][4]) for c in cases])
write('framework/uses.csv',[dict(purpose=k,feature_ids=v) for k,v in purpose.items()])
data={'features':ft,'entries':entries,'cases':cases,'purpose':purpose,'special':special}
packed=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
html=(R/'template.html').read_text('utf8').replace('@@CSS@@',(R/'ui.css').read_text('utf8')).replace('@@DATA@@',packed)
(R/'固体外显特征手册.html').write_text(html,encoding='utf8')
print('features',len(ft),'domains',len(set(r['domain'] for r in feat)),'routed',len(routes),'cases',len(cases),'purposes',len(purpose),'html_bytes',len(html.encode()))
