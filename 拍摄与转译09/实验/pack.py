"""Build the field edition from our two UTF-8 notes. Only non-sensitive portable files go in the ZIP."""
from pathlib import Path
import re,html,csv,hashlib,zipfile,json
here=Path(__file__).resolve().parent;root=here.parent
def read(p): return p.read_text('utf-8-sig')
def sha(b): return hashlib.sha256(b).hexdigest()
verified=json.loads(read(here/'网页核验/tested.json'))
assert sha((root/'补拍机位.html').read_bytes())==verified['sha256']
assert {r['width'] for r in verified['output'] if not r['errors']}=={390,1440}
files=['随身手册.html','补拍机位.html','手机采集清单.csv','先拍4张清单.csv','补拍16张清单.csv','专项近照清单.csv','扫描72张清单.csv']
matrix=[
['P00','定位与定尺','推荐','物体不动，拍正面定位并记两条独立实测长度','量出底座两角距离，再用另一方向距离或整体高度核验。','一条定尺，另一条验证'],
['V00','拍前试录','推荐','同一颗主摄试录 5 秒，停下放大看','黑发、手指、靴线无明显拖影，亮面不过曝，无条纹和换镜。','仅试录，测试后再决定'],
['V01','低位环绕','优先','俯角约 5°，从正面向透明罩一侧绕行，30 到 45 秒一圈','首尾停两秒。带尾和底座不出画，确认膝与靴尖遮挡次序。','排除留验方向附近片段再抽帧'],
['V02','高位环绕','按需','俯角 35° 到 40°，两圈之间拍逐渐升高的过渡','发顶、肩甲、叶舟、手背、飘带带根。也可改拍 A05 到 A08。','排除留验方向附近片段再抽帧'],
['B01–B06','六张独立清晰近照','推荐','主角正侧脸、蓝发小像眼高、罩沿两角和后跟背篮','留一张可关联全身的中景。在 16 张清单中逐一勾选。','只用于对应局部'],
['L01','固定手机，移动光源','按需','固定曝光和白平衡，侧光左右、上下扫过','黑袖、鞋底、靴筒红线的亮暗是否随光线变化。','只作细节和材质参考'],
['L02','透明罩同机位前后对照','按需','相机、物体、灯都不动，换白底及黑底各拍一张','罩沿、内件、反光是否分离。','只作透明材质参考'],
['AUX','选一种应用试录','可选','手机支持时先扫有纹理纸盒与尺，约 90° 后返回','有原图、可读标定、姿态和对应时间，深度不重投重复计数。','检查通过才采用相应通道'],
['C01、C02','留验两张','推荐','方位 335° 和 115°，俯角 18°，若重复则换一个未覆盖高度','独立存放，不混入视频抽帧、姿态拟合、纹理或点云。','否'],
['P01','拍后核验','推荐','再拍正面，记录位置变化，按原文件复制全部资料','保留顺序、原视频和配套文件，确认屏幕放大后无虚焦。','仅验收摆位与资料完整性']]
with (root/files[2]).open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,quoting=csv.QUOTE_ALL)
    w.writerow(['编号','任务','优先级','操作','检查项','用途','实际文件','状态批次','备注'])
    for row in matrix:w.writerow(row+['','',''])
counts={}
for file in files[2:]:
    with (root/file).open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
    assert len(set(map(len,rows)))==1
    counts[file]=len(rows)-1
assert [counts[f] for f in files[2:]]==[10,4,16,6,72],counts
mapping={'视频与手机采集.md':'v','拍摄与转译研究.md':'p'}
anchors=[];local=set();web=set()
esc=html.escape
def inline(s):
    def replace(m):
        name,href=m[1],html.unescape(m[2])
        if href.startswith('https://'): web.add(href)
        else:
            assert (root/href).is_file(),href
            local.add(href)
            if href in mapping: href='#'+mapping[href]
            elif href not in files:return f'<span class="record">{name}</span>'
        return f'<a href="{esc(href,quote=True)}">{name}</a>'
    return re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',re.sub(r'\[([^]]+)\]\(([^)]+)\)',replace,esc(s)))
def cell(a):return [p.strip() for p in a.strip('|').split('|')]
def make(file,id):
    lines=read(root/file).splitlines()
    buf=[];i=0
    while i<len(lines):
        row=lines[i].strip();i+=1
        if not row or row.startswith('2026 年'):continue
        if row.startswith('# '):
            buf.append(f'<h2 id="{id}">{inline(row[2:])}</h2>');continue
        if row.startswith('## '):
            n,name=row[3:].split('　',1);anchors.append((id+n,name))
            buf.append(f'<h3 id="{id+n}"><b>{n.zfill(2)}</b>{inline(name)}</h3>');continue
        if row.startswith('### '):
            buf.append(f'<h4>{inline(row[4:])}</h4>');continue
        if row.startswith('|'):
            keys=cell(row);assert lines[i].startswith('|---')
            i+=1;buf.append('<table><thead><tr>'+''.join('<th>'+inline(k)+'</th>' for k in keys)+'</tr></thead><tbody>')
            while i<len(lines) and lines[i].startswith('|'):
                vals=cell(lines[i]);i+=1;assert len(vals)==len(keys)
                buf.append('<tr>'+''.join(f'<td data-label="{esc(k)}">{inline(x)}</td>' for k,x in zip(keys,vals))+'</tr>')
            buf.append('</tbody></table>');continue
        if row.startswith('- ') or re.match(r'^\d+\. ',row):
            ol=row.startswith('- ');tag='ul' if ol else 'ol';rx=r'^- ' if ol else r'^\d+\. '
            i-=1;buf.append('<'+tag+'>')
            while i<len(lines) and re.match(rx,lines[i]):
                buf.append('<li>'+inline(re.sub(rx,'',lines[i]))+'</li>');i+=1
            buf.append('</'+tag+'>');continue
        buf.append('<p>'+inline(row)+'</p>')
    return '<article>'+''.join(buf)+'</article>'
matter=''.join(make(file,id) for file,id in mapping.items())
nav=''.join('<section><h4>'+t+'</h4>'+''.join('<a href="#'+j+'">'+esc(q)+'</a>' for j,q in anchors if j[0]==k)+'</section>' for k,t in [('v','视频与传感器'),('p','照片与建模')])
body='''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>绯色三重奏 · 手机拍摄手册</title>
<style>'''+read(here/'theme.css')+read(here/'handbook.css')+'''</style></head>
<body id="top">
<header><div><a href="#top">绯色三重奏</a><div class="links"><a href="#v3">选应用</a><a href="#p3">选角度</a><a class="go" href="补拍机位.html">看三维机位</a></div></div></header>
<main>
<small>实拍手册　 /　 2026.12.12</small>
<h1>用手机拍清这组三件手办</h1>
<p class="lede">先看清手和袖怎么接、飘带怎样分叉，再靠近拍眼睛和罩沿。选一条主路线，拍完回看缺口。</p>
<div class="quick">
<section><h4>带手机绕拍</h4><p>主摄试录 5 秒。物体不动，俯角约 5°，用 30 至 45 秒绕一圈。停稳拍 6 张特写，另存 2 张留验。看不到发顶时再拍高位。</p><a href="手机采集清单.csv">下载手机采集清单</a></section>
<section><h4>只拍静态照片</h4><p>时间紧就先拍透明罩侧、正背、蓝发侧前、透明罩侧前高位。完整补拍时用 8 张全景、6 张特写和 2 张留验。</p><a href="补拍16张清单.csv">下载 16 张机位清单</a></section>
</div>
<nav>'''+nav+'''</nav>
<p class="note">拍摄时请保留原文件。手册与机位页可离线使用，外部资料需联网。文中的实验记录与脚本在项目版研究文档中提供。手机侧未做真机测试。</p>
'''+matter+'''<footer><a href="#top">回到拍摄清单 ↑</a></footer></main></body></html>'''
(root/files[0]).write_text(body,encoding='utf8')
archive=root/'随身拍摄包.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    for file in files:z.write(root/file,file)
with zipfile.ZipFile(archive,'r') as z:
    assert z.namelist()==files and z.testzip() is None
    for file in files:assert z.read(file)==(root/file).read_bytes()
summary=dict(sha256=sha(archive.read_bytes()),bytes=archive.stat().st_size,contents=files,csventries=counts,docsLocalLinksVerified=len(local),externalReferences=len(web),htmlTopics=len(anchors))
print(summary)
(here/'核对与打包.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
