"""A local page presenting unmodified browser captures of the two iterations."""
from pathlib import Path
import base64
root=Path(__file__).resolve().parents[1];work=root/'工作';out=root/'02-产品'
sections=[
 ('第一次用，直接拍',['simple-390','simple-next','simple-missing'],['先拍正面 · 不选模板','拍完换角度 · 只给下一个动作','漏一张 · 点空位补上']),
 ('取景时要读多少',['390','mob-390'],['旧版同时显示示意盘、机位号和角度','新版先告诉人往哪边走，点提示再展开']),
 ('图线用在能对准的地方',['mob-orbit','mob-label','mob-space'],['单件绕拍 · 四个短角提醒留边','拍小字 · 短横线让出中间的笔画','拍房间 · 一条竖线对照门框']),
 ('画面可以没有线',['mob-relief','mob-glass','mob-macro'],['拍浅纹 · 灯泡和方向放在图外','拍透明罩 · 留出真正的壳边','拍小零件 · 刻度由实物提供']),
 ('操作不必挤在取景页',['mob-menu','mob-help','mob-review'],['点场景换路线','点动作看拍法','拍后撤线，确认一件事'])]
def picture(k):
 return 'data:image/png;base64,'+base64.b64encode((work/(k+'.png')).read_bytes()).decode()
html="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>取景图示对照</title><style>
*{box-sizing:border-box}body{background:#edece8;color:#202222;margin:auto;padding:36px 22px 60px;max-width:1136px;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Microsoft YaHei",sans-serif}
header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}h1,h2,p,figure{margin:0}h1{font-size:30px}h2{font-size:22px;font-weight:630;margin-bottom:22px}a{color:#fafafa;background:#181919;text-decoration:none;border-radius:50px;display:inline-block;padding:11px 19px}p{margin:12px 0 29px;color:#545852}
section{padding:28px 0 36px;border-top:1px solid #cbc9c3}div{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:30px}img{width:100%;display:block;border-radius:23px;box-shadow:0 11px 23px -15px #1918199f}figcaption{font-size:15px;margin-top:16px}
#c1 div{max-width:765px;grid-template-columns:repeat(2,minmax(0,1fr))}
@media(max-width:720px){div,#c1 div{display:flex;gap:18px;overflow-x:auto;scroll-snap-type:x mandatory;padding:1px 1px 15px}figure{flex:0 0 min(84%,320px);scroll-snap-align:start}body{padding:22px 16px}h1{font-size:24px}}
</style></head><body><header><h1>随拍　/　取景图示对照</h1><a href="移动取景样机.html">试一遍新样机　↗</a></header><p>同一尺寸下的演练截图。小屏左右滑动查看。静态示例用于说明构图与交互，未调用真实摄像头。</p>"""
for i,(title,keys,labels) in enumerate(sections):
 html+='<section id="c'+str(i)+'"><h2>'+title+'</h2><div>'+''.join('<figure><img src="'+picture(k)+'" alt="'+t+'"><figcaption>'+t+'</figcaption></figure>' for k,t in zip(keys,labels))+'</div></section>'
(out/'取景对照.html').write_text(html+'</body></html>','utf8')
