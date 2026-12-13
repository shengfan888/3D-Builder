"""Static reader for this edition's trusted, local Markdown subset."""
from pathlib import Path
from html import escape as esc
import posixpath,re,json,hashlib
root=Path(__file__).resolve().parents[1]; work=root/'工作'
pages=[
 ('00-阅读入口.md','00','先看方案'),
 ('02-产品/04-第一次用怎么拍.md','01','第一次怎么拍'),
 ('02-产品/01-使用流程与范围.md','01a','项目与完整流程'),
 ('02-产品/03-移动取景决策.md','02','进阶提示与图示'),
 ('02-产品/02-取景与交互规范.md','02a','原路线与框线基线'),
 ('04-项目管理/01-采集建档与交接.md','03','项目与资料管理'),
 ('03-研发/03-开发计划与交付顺序.md','04','开发排期'),
 ('03-研发/01-iOS实现与真机测试.md','05','iPhone 实现与签名'),
 ('03-研发/02-数据协议与恢复.md','06','文件与数据协议'),
 ('05-核验/验收与实测边界.md','07','验收与实验'),
 ('01-现状/历史与取舍.md','08','历次结论'),
 ('01-现状/代码与产物地图.md','09','代码与产物地图'),
 ('01-现状/盘点结果.md','10','历史核对')]
ids={path:'topic'+num for path,num,txt in pages}
links=set()
def text(s,name):
 def url(m):
  label,path=m.groups();raw=path.replace('&amp;','&')
  if raw.startswith('https://'):t=raw;attr=' target="_blank" rel="noreferrer"'
  else:
   rel=posixpath.normpath(posixpath.join(posixpath.dirname(name),raw))
   assert not rel.startswith('..') and (root/rel).is_file(),(name,rel)
   links.add(rel)
   if rel in ids:t='#'+ids[rel];attr=''
   else:t=rel;attr=' target="_blank" rel="noopener"'
  return '<a href="'+esc(t,quote=True)+'"'+attr+'>'+label+'</a>'
 return re.sub(r'\[([^\]]+)\]\(((?:[^()]+|\([^()]*\))+)\)',url,re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',esc(s)))
def chapter(path,num,caption):
 src=(root/path).read_text('utf8')
 out=['<article id="topic'+num+'"><div class="kicker">第 '+num+' 节　/　'+caption+'</div>'];opened=None;n=0
 def close():
  nonlocal opened
  if opened:out.append('</table></div>' if opened=='table' else '</'+opened+'>');opened=None
 for line in src.splitlines():
  s=line.strip()
  if not s:close();continue
  if s.startswith('|'):
   if not opened=='table':
    close();out.append('<div class="scroll" tabindex="0" role="region" aria-label="横向滚动表格"><table>');opened='table';n=0
   cols=s.strip('|').split('|')
   if all(re.fullmatch(r'[: -]+',x) for x in cols):continue
   tag='th' if n==0 else 'td';n+=1
   out.append('<tr>'+''.join('<'+tag+'>'+text(x,path)+'</'+tag+'>' for x in cols)+'</tr>');continue
  if re.match(r'^\d+\. ',s) or s.startswith('- '):
   k='ul' if s.startswith('- ') else 'ol'
   if opened!=k:close();out.append('<'+k+'>');opened=k
   out.append('<li>'+text(s.split(' ',1)[1],path)+'</li>');continue
  close()
  heading=re.match(r'^(#+) (.*)',s)
  if heading:
   level=min(4,len(heading[1])+1);out.append(f'<h{level}>'+text(heading[2],path)+f'</h{level}>')
  else:out.append('<p>'+text(s,path)+'</p>')
 close();out.append('<p class="original"><a href="'+path+'">查看本节 Markdown 原稿</a>　<a href="#top">回到目录</a></p></article>')
 return '\n'.join(out)
css=(work/'field.tokens.css').read_text('utf8').split('main{--fs-body')[0]
nav=''.join(f'<a href="#topic{num}"><span>{num}</span>{caption}</a>' for path,num,caption in pages)
articles=''.join(chapter(*page) for page in pages)
style="""
*{box-sizing:border-box}html{scroll-padding:18px;background:var(--surface-2);color:var(--text);font:16px/1.83 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}
body{margin:0}a{color:var(--brand);text-underline-offset:4px}a:hover{color:var(--brand-press);text-decoration-thickness:2px}:focus-visible{outline:3px solid var(--brand);outline-offset:2px}
main{width:min(1270px,94%);margin:auto;display:grid;grid-template-columns:242px minmax(0,1fr);gap:clamp(28px,5vw,84px)}
aside{position:sticky;top:0;align-self:start;max-height:100vh;padding:36px 0 18px;overflow:auto}
h1{font-size:var(--fs-2xl);margin:0}small,.kicker{font-size:var(--fs-sm);font-weight:650;color:var(--brand);letter-spacing:.07em}
summary{min-height:44px;cursor:pointer;padding-top:12px;color:var(--brand);font-weight:600}nav{display:grid;margin-top:6px;padding:12px 0;border-block:1px solid var(--line)}
nav a{display:flex;align-items:center;gap:15px;min-height:44px;text-decoration:none;color:var(--text);font-size:var(--fs-lg);padding:4px 9px 4px 4px}nav a:hover{background:var(--fill-2)}
nav span{font-size:var(--fs-sm);color:var(--brand);font-variant-numeric:tabular-nums}
.open{display:flex;align-items:center;justify-content:center;min-height:46px;background:var(--brand);border-radius:var(--r-s);color:var(--surface);text-decoration:none;margin-top:19px;font-weight:650}
.open:hover{background:var(--brand-press);color:var(--surface)}.read{min-width:0}article{border-top:1px solid var(--line-2);padding:36px 0 20px;overflow-wrap:anywhere}
article:first-child{border:0}article:target .kicker{font-weight:800}h2,h3,h4{line-height:1.38;text-wrap:pretty}h2{font-size:clamp(24px,3vw,34px);margin:8px 0 14px}h3{font-size:var(--fs-2xl);margin:32px 0 12px}h4{font-size:var(--fs-xl);margin:20px 0 6px}
p{margin:10px 0}p,li{max-width:53em}ul,ol{padding-left:1.5em}li{padding-left:5px;margin:10px 0}li::marker{color:var(--brand);font-weight:700}
.scroll{overflow:auto;max-width:100%;margin:14px 0 24px;border-bottom:1px solid var(--line-2)}
table{border-collapse:collapse;width:100%;min-width:min(700px,80vw);font-size:var(--fs-lg);line-height:1.65;text-align:left}th,td{padding:12px 14px;vertical-align:top;border-top:1px solid var(--line);min-width:8em}th{background:var(--fill-2);font-weight:650}td:first-child{font-weight:600}tr:hover td{background:var(--surface)}
.original{font-size:var(--fs-md);margin-top:22px;color:var(--text-2)}.jump{display:none}
@media(max-width:850px){main{display:block;width:min(91%,700px)}aside{position:relative;max-height:none;padding-top:22px}nav{grid-template-columns:1fr 1fr;margin-top:9px;gap:1px 9px}nav a{gap:6px;line-height:1.4;font-size:var(--fs-md)}article{padding:22px 0}table{min-width:650px}.jump{display:block;color:var(--text-2);font-size:var(--fs-sm)}}
@media print{aside,.original{display:none}main{display:block;width:100%}article{break-before:page;overflow:visible}article:first-child{break-before:auto}.scroll{overflow:visible}table{min-width:0;font-size:var(--fs-xs)}th,td{min-width:0;padding:4px}tr{break-inside:avoid}}
"""
page='<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>采样设计与项目管理 · 14</title><link rel="stylesheet" href="reading.tokens.css"><style>'+style+'</style></head><body id="top"><main><aside><small>三维资产　/　14</small><h1>采样设计与项目管理</h1><a class="open" href="02-产品/移动取景样机.html" target="_blank" rel="noopener">开始拍摄练习　↗</a><details><summary>查看完整目录</summary><nav aria-label="阅读目录">'+nav+'</nav></details><p class="jump">宽表格可左右滑动。</p></aside><div class="read">'+articles+'</div></main></body></html>'
(work/'reading.tokens.css').write_text(css,'utf8')
(work/'read.html').write_text(page,'utf8')
(root/'打开采样设计.html').write_text(page.replace('<link rel="stylesheet" href="reading.tokens.css">','<style>'+css+'</style>'),'utf8')
print('chapters',len(pages),'linked local docs',len(links))
