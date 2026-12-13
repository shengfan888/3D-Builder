"""One content set for the review UI, CSV and phone-sized previews."""
from pathlib import Path
import csv,json,base64,subprocess,shutil
root=Path(__file__).resolve().parents[1];src=root/'工具';out=root/'02-产品';w=root/'工作';photos=root/'06-原始资料'
g=json.loads((out/'场景策略.json').read_text('utf8'))
g['displayVersion']='phone.1.1'
# Cue, optional explanation, after-shot decision, icon, viewfinder ink. No inferred coordinates.
phrases={
 'group':('手办补拍','补齐侧面、顶部和细节',[
 ('绕到透明罩这一侧','从正面往右绕，三件手办都留在画面里。','靴尖和罩顶分开了吗？','right','outside'),
 ('绕到正背面','带上底座的两个转角，别切掉飘带末端。','看得清飘带从哪接出来吗？','back','outside'),
 ('绕到蓝发小像这边','往蓝色头发这边走，直到耳机不挡住蝴蝶。','蝴蝶和袖口分开了吗？','left','outside'),
 ('从蓝发这边往正面走','指尖和带尾都放进画面，看到间隙再停。','手指和飘带都拍全了吗？','right','outside'),
 ('抬高手机，拍头顶','站在透明罩这边，向下看，露出头发中缝。','耳朵根部和肩膀看得清吗？','up','outside'),
 ('从右后方往下拍','站到透明罩的后面，稍微抬高手机。','后跟和篮口分开了吗？','up','outside'),
 ('从左后方拍带子根部','在蓝发小像后方抬高手，拍到肩膀后面。','带子接在哪里看得清吗？','up','outside'),
 ('从左前方拍整个底座','站在蓝发小像这一边，往下看。','底座有没有缺角？','up','outside'),
 ('和主角的眼睛一样高','从透明罩这一侧看，直到主角两只眼睛都露出来。','两只眼睛都清楚吗？','eye','none'),
 ('从侧面拍鼻尖','绕到主角侧面，让鼻尖落在脸的外沿。','鼻尖和头发分开了吗？','side','none'),
 ('靠近拍蓝发小像的眼睛','让两眼和额头都在画面内。靠太近变糊就退一点。','能看出哪只眼睛睁着吗？','eye','none'),
 ('低一点，拍透明罩下沿','让手机靠近罩口高度，避开最亮的反光。','能分清罩边和里面的脸吗？','down','none'),
 ('侧移，让罩边露出来','向透明罩这边挪一小步，直到边缘不被耳朵挡住。','能看出外壳和耳朵的空隙吗？','right','none'),
 ('从背后拍篮口和后跟','带上一点袖子，方便看出篮子的位置。','后跟和篮口能分开看吗？','back','none'),
 ('从蓝发这边拍全套','留给最后检查用。站到正面偏左一点，手机稍微抬高。','整套都在画面里吗？','lock','none'),
 ('从透明罩后面拍全套','留给最后检查用。站在透明罩侧后方，拍全底座。','手、靴尖和飘带都在吗？','lock','none')]),
 'label':('文字与包装','看清小字、符号和边缘',[
 ('把标签和盒角一起拍','先退一点，让人看出标签在盒子的哪一面。','认得出是哪一面吗？','fit','outside'),
 ('摆正手机，拍全这行字','让文字顺着两条短线，两头都留点空。','头尾两个字也能读清吗？','align','type'),
 ('往左挪，避开反光','保留同一行字，留一点转角。','亮斑还挡着字吗？','left','none'),
 ('换另一侧看字的边缘','从侧面看，字有没有凸起或凹下去。','能分清印字和刻字吗？','right','none')]),
 'relief':('细纹与浮雕','分辨衣褶、刻痕和阴影',[
 ('架稳手机，先拍一张','先用均匀柔光。之后手机和物体都别动。','同一处花纹能找到吗？','anchor','none')]+[
 ('只移灯，放在'+side+'边','手机不动。让光从'+side+'边照过来，别让手机投下影子。','同一条纹路的阴影变了吗？','lamp'+k,'none') for side,k in [('左','L'),('右','R'),('上','U'),('下','D')]]),
 'glass':('透明与反光','让亮斑离开要看的地方',[
 ('把外沿完整拍下来','先在原来的光线下拍一张，带上底部支撑。','最亮的边缘还能看清吗？','fit','outside'),
 ('手机不动，换深色背景','把深色纸放在物体后面。不能换背景就选稍后拍。','外沿的亮线连起来了吗？','dark','none'),
 ('手机不动，换浅色背景','尽量不要动到物体，拿浅色纸替换深色纸。','看得清里面的东西吗？','light','none'),
 ('挪一小步，避开亮斑','稍微左右移动，看到外壳和里面的东西分开再拍。','亮斑还挡着边缘吗？','side','none')]),
 'macro':('小零件','记录大小、齿数和厚度',[
 ('把尺子放到零件旁边','尺子和要量的边尽量在同一平面。','刻度和两端都清楚吗？','ruler','outside')]+[
 ('看清'+part+'再拍','固定手机和物体。能主动对焦时自己选清楚的位置，太近就退一点。','这部分的边能数清吗？','near','none') for part in ['前沿','中间','后沿']]+[
 ('换到侧面拍厚度','保持零件不动，降低手机。','两层之间的缝看得见吗？','side','none')]),
 'space':('家具与房间','连起转角、地面和门口',[
 ('选一个门角当起点','站稳，先拍一个容易认出的门角或柜子。','起点下次还能认出来吗？','level','vertical'),
 ('往旁边走，留住上个角','先看路，站稳再拍。上一张的门角也要拍进去。','两张都看得到同一个角吗？','right','none'),
 ('把墙角两边一起拍','停在能看到墙角两面的地方，留一点地面。','转角两边都在吗？','level','vertical'),
 ('蹲低一点，拍柜脚','看清柜子和地面接触的位置。','柜脚和墙缝能分开看吗？','down','none'),
 ('回到起点再拍一张','站到起点旁边，拍到最初那个门角。','能和第一张对上吗？','back','none')])
}
ring=[]
for i in range(72):
 first=i%24==0
 entry=['拍全物体，底部留点空','抬高一点，再拍一圈','再抬高，拍到顶面'][i//24]
 cue=entry if first else ('回到这一圈的起点附近' if i%24==23 else '往右挪一小步再拍')
 ring.append((cue,'绕物体走，不要只转手机。下一张里还能看到刚才的大部分花纹。','上下都留出一点空了吗？' if first else '还能看到刚才那块花纹吗？',('up' if i else 'fit') if first else 'right','outside'))
phrases['orbit']=('单件绕拍','绕一件物体拍低、中、高三圈',ring)
lines=[]
for s in g['scenes']:
 name,why,items=phrases[s['id']];s['name']=name;s['why']=why
 assert len(items)==len(s['slots'])
 for i,(q,t) in enumerate(zip(s['slots'],items)):
  assert len(t[0])<=15 and '°' not in t[0]
  q['mobile']=dict(zip(['cue','why','check','icon','ink'],t))
  lines.append([name,q['id'],*t])
with (out/'移动提示逐条对照.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f);wr.writerow(['场景','原编号','取景只说','点开才看','拍后只问','图示','画面辅助']);wr.writerows(lines)
payload=dict(version=g['displayVersion'],base=g['version'],templates={s['id']:{'name':s['name'],'why':s['why'],'slots':{q['id']:q['mobile'] for q in s['slots']}} for s in g['scenes']})
(out/'移动提示.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),'utf8')
images={n:'data:image/jpeg;base64,'+base64.b64encode(next(photos.glob(nm+'*.jpg')).read_bytes()).decode() for n,nm in [(7,'ref-07'),(5,'ref-05'),(6,'ref-06')]}
page=(src/'移动版.html').read_text('utf8').replace('/*CONFIG*/',json.dumps(g,ensure_ascii=False)).replace('/*PHOTOS*/',json.dumps(images))
(w/'mobile.html').write_text(page,'utf8')
for f in ['lens.tokens.css','mobile.js','对象示意.js']:shutil.copyfile(src/f,w/f)
tool=Path.home()/'.agents/skills/frontend-taste/scripts/inline.mjs'
if tool.is_file():subprocess.run(['node',str(tool),str(w/'mobile.html'),'--strict-offline','-o',str(out/'完整路线演练.html')],check=True)
else:
 page=page.replace('<link rel="stylesheet" href="lens.tokens.css">','<style>'+(src/'lens.tokens.css').read_text('utf8')+'</style>')
 for k in ['对象示意.js','mobile.js']:page=page.replace('<script src="'+k+'"></script>','<script>'+(src/k).read_text('utf8')+'</script>')
 (out/'完整路线演练.html').write_text(page,'utf8')
print('mobile',len(lines),'longest',max(len(v[2]) for v in lines))
