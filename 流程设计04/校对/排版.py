"""用统一的 Markdown 生成自包含的阅读版，不触碰资产或生产系统。"""
from pathlib import Path
import base64,csv,re,html,json
I=Path(__file__).resolve().parent
D=I.parent
P=D.parent/'开源验证03'
def read(f):return f.read_text(encoding='utf-8-sig')
def esc(s):return html.escape(s,quote=True)
def url(b,mime):return 'data:'+mime+';base64,'+base64.b64encode(b).decode()
def inline(s):
    s=esc(s)
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:'<span title="原始文件位置　'+m[2]+'">'+m[1]+'</span>',s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    return re.sub(chr(96)+r'([^'+chr(96)+r']+)'+chr(96),r'<code>\1</code>',s)
def table(data):
    assert all(len(r)==len(data[0]) for r in data)
    heads=data[0]
    body='<thead><tr>'+''.join('<th scope="col">'+inline(s)+'</th>' for s in heads)+'</tr></thead><tbody>'
    for r in data[1:]:
        body+='<tr><th scope="row">'+inline(r[0])+'</th>'
        for key,value in zip(heads[1:],r[1:]):
            body+='<td><span class="p-key">'+esc(key)+'</span>'+inline(value)+'</td>'
        body+='</tr>'
    return '<table class="p-grid">'+body+'</tbody></table>'
def markup(s):
    a=[];ls=s.strip().splitlines();i=0
    while i<len(ls):
        l=ls[i];i+=1
        if not l.strip():continue
        if l.startswith(chr(96)*3):
            m=[]
            while i<len(ls) and not ls[i].startswith(chr(96)*3):
                m.append(ls[i]);i+=1
            a.append('<pre>'+esc('\n'.join(m))+'</pre>');i+=1
        elif l.startswith('|'):
            m=[]
            while l.startswith('|'):
                if not l.startswith('|---'):m.append([x.strip() for x in l[1:-1].split('|')])
                if i==len(ls) or not ls[i].startswith('|'):break
                l=ls[i];i+=1
            a.append(table(m))
        elif l.startswith('> '):a.append('<blockquote>'+inline(l[2:])+'</blockquote>')
        elif l.startswith('#'):
            t=l.split(' ',1)
            assert len(t)==2
            tag='h3' if len(t[0])<=2 else 'h4'
            a.append('<'+tag+'>'+inline(t[1])+'</'+tag+'>')
        elif l.startswith('- ') or re.match(r'\d+\. ',l):
            ul=l.startswith('- ')
            tag='ul' if ul else 'ol'
            m=[]
            while True:
                m.append('<li>'+inline(l.split(' ',1)[1])+'</li>')
                if i==len(ls) or not (ls[i].startswith('- ') if ul else re.match(r'\d+\. ',ls[i])):break
                l=ls[i];i+=1
            a.append('<'+tag+'>'+''.join(m)+'</'+tag+'>')
        else:a.append('<p>'+inline(l)+'</p>')
    return '\n'.join(a)
def pick(n):return read(next(D.glob(f'{n:02}-*.md')))
def article(k,t,s,sub):
    return '<details class="p-article" id="'+k+'"><summary><span>'+t+'</span><small>'+sub+'</small></summary><div class="p-text">'+markup(s)+'</div></details>'
brief=pick(2).split(chr(96)*3+'text\n')[1].split(chr(96)*3)[0].strip()+'\n'
(D/'任务单.txt').write_text(brief,'utf8')
steps=re.findall(r'^\| (S[1-5]) (.*?) \|',pick(1),re.M);assert len(steps)==5
panels=[];tabs=[]
info=[('手办正面','把正面表现与实物复刻分开验收','即使还不清楚额点的工艺，也可以先做正面粗稿。实物尺寸和背面未拍到的区域继续待证。'),('网站双柜','点中正确的商品，另一件也要保持原状','以装配地标为依据，核对真实变色结果。换序与换错表是两个不同的试验。'),('房间装配','新场景必须重新验证空间关系','同一件资产放进另一个房间，旧的支撑、净距和遮挡结论不会自动成立。'),('陶杯小图','一句描述就能启动的短流程','首版同时完成定形和制作。直接检验最终小图，省去网页交互与压缩环节。')]
for i,part in enumerate(re.split(r'^## K[1-4]　',pick(3),flags=re.M)[1:]):
    title,body=part.split('\n',1);t=i+1
    name,headline,sub=info[i]
    tabs.append(f'<button type="button" class="btn {"btn-primary" if i==0 else "btn-ghost"}" id="btn{t}" aria-pressed="{"true" if i==0 else "false"}" aria-controls="case{t}" data-idx="{t}">{name}</button>')
    m=re.search(r'\| 步骤 \| 操作与检查 \| 拦截条件 \|\n(.*?\n\| S5 [^\n]*)',body,re.S)
    assert m
    parts=m[1].splitlines()[1:];assert len(parts)==5
    strip=[]
    for j,row in enumerate(parts):
        code,task,stop=[x.strip() for x in row[1:-1].split('|')]
        assert steps[j][0]==code
        strip.append(f'<li><div class="p-step"><b>{code}</b>{steps[j][1]}</div><p>{inline(task)}</p><p class="p-stop"><span>注意</span>{inline(stop)}</p></li>')
    lower=body[:m.start()]+body[m.end():]
    lower=lower.replace('### 全件怎么走','')
    panels.append(f'<section class="p-case" id="case{t}" aria-labelledby="btn{t}"'+(' hidden' if i else '')+'>'+f'<div class="p-print">{esc(title)}</div><h2>{headline}</h2><p class="p-lede">{sub}</p><div class="p-rule" aria-hidden="true"><span>生产步骤</span><span>本步怎么做</span><span>什么情况需要停下或改道</span></div><ol class="p-steps">{"".join(strip)}</ol><details class="p-next"><summary>展开{name}的完整任务与异常处理</summary><div class="p-text">{markup(lower)}</div></details></section>')
assert len(panels)==4
docs=''.join(article('doc'+str(n),name,pick(n).split('\n',1)[1],sub) for n,name,sub in [
(1,'01　生产流程','拆分用途、条件分支、放行与返工'),
(2,'02　任务单与异常恢复','派工、断线、重试额度、版本回退'),
(4,'04　ABC 对抗与裁决','三份初案、11 条质询与取舍'),
(5,'05　试点与维护','试点顺序、最少开发、成本口径'),
(6,'06　校对记录','复核边界、判定用例和依据复算')])
docs+=article('proof','附录　已有证据的适用范围',read(D/'依据与适用范围.md').split('\n',1)[1],'从既有试验推到流程建议')
drafts=[]
for f in [D/'评审/00-共同题目.md',*sorted((D/'评审').glob('*-初案.md')),*sorted((D/'评审').glob('*-交叉质询.md'))]:
    title,s=read(f).strip().split('\n',1)
    drafts.append(article('r'+str(len(drafts)),esc(title[2:]),s,''))
tests=[]
rows=list(csv.DictReader(read(I/'判定用例.csv').splitlines()))
for mode in ['可交付','待修','待证']:
    subset=[r for r in rows if r['预期判定']==mode]
    tests.append('<details class="p-next"><summary>'+mode+'　'+str(len(subset))+' 条</summary>'+table([['编号','假设情境','下一步']]+[[r['用例'],r['用途或问题'],r['下一步']] for r in subset])+'</details>')
shell=[]
for f,t,cap in [('blend-glass','内件消失','混合透明，环上可辨 0/4'),('blend-noDepth','形状回来了，颜色仍错','关闭深度写入，最大通道差 109'),('mask-glass','形状与颜色均符合本例要求','二值遮罩，最大通道差 0')]:
    data=(P/'shell/views'/(f+'-0.png')).read_bytes()
    shell.append('<figure><img alt="'+t+'" src="'+url(data,'image/png')+'"><figcaption><strong>'+t+'</strong>'+cap+'</figcaption></figure>')
res=read(I/'阅读版模板.html')
for k,s in dict(CSS=read(P/'indexing/ui.css'),CASE=''.join(panels),BTNS=''.join(tabs),SECT=docs,DRAFT=''.join(drafts),TESTS=''.join(tests),SHELL=''.join(shell),TXT=url(b'\xef\xbb\xbf'+brief.encode(),'text/plain;charset=utf-8'),CSV=url(b'\xef\xbb\xbf'+read(I/'判定用例.csv').encode(),'text/csv;charset=utf-8')).items():
    res=res.replace('@@'+k+'@@',s)
assert '@@' not in res
(D/'工作流程设计.html').write_text(res,encoding='utf8')
