from pathlib import Path
import csv, json
home=Path(__file__).resolve().parents[1];src=home.parent/'采集与画质13'/'结果';target=home/'02-产品'
def rows(n):
 with (src/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def shot(code,name,cue,check,overlay,role='fit',az=None,el=None):
 return dict(id=code,name=name,cue=cue,check=check,guide=overlay,role=role,planAz=az,planDown=el)
sets=[]
def scene(code,title,subject,legend,action,slots,tags):
 sets.append(dict(id=code,title=title,subject=subject,legend=legend,stop=action,tags=tags,slots=slots))
small=[]
notes=['向透明罩侧移动，让靴尖离开罩顶。','移动到正背，保留底座和所有带尾。','绕到蓝发侧，分开耳机与袖口。','在蓝发侧前方，留出带尾和指尖。','抬高手机，看清发顶与肩甲间隙。','抬高到右后方，分开后跟和篮口。','从左后上方看带根与背发。','从左前上方看袖口与底座。','降到眼高，带上发际和衣领。','向侧面移动，鼻尖移到轮廓上。','平视小像，分清一闭一睁与额点。','靠近罩沿，保留内件和下颌。','移到侧前方，让耳朵与罩沿分开。','从后跟拍到篮口，留住支撑腿。','只作留验，蓝发侧前方稍高。','只作留验，透明罩侧后方稍高。']
for i,r in enumerate(rows('手办补拍16张.csv')):
 small.append(shot(r['机位'],r['主题'],notes[i],r['验收'],'edge' if i<8 else 'detail' if i<14 else 'test','fit' if i<8 else 'reference' if i<14 else 'holdout',int(r['方位度']),int(r['俯角度'])))
scene('group','手办补拍','三件组像','四角保留外沿，圆点表示计划机位。正面朝下，透明罩在右。','看清连接和间隙。场景动过就另建摆位。',small,['套组手办','薄片与镂空'])
sets[0]['quick']=['A01','A02','A04','A05']
large=[]
for i,r in enumerate(rows('单件扫描72张.csv')):
 large.append(shot(r['机位'],['低位圈','中位圈','高位圈'][i//24]+' · 第 '+str(i%24+1)+' 张','对准起点，保留整件和固定标记。' if not i%24 else '移一格再停稳，保留上一张大部分表面。','回看两帧，检查同一块表面约七成重叠。看不清就加过渡帧。','orbit','fit',int(r['方位度']),int(r['俯角度'])))
scene('orbit','单件环绕','桌面单件','角标提醒留边。环上的点表示计划进度，不能测量实际重叠率。','三圈完成后检查盲区。连接帧和另拍的 4 至 6 张留验单独建组。',large,['白色或弱纹理','天然不规则表面'])
def build(prefix,items):return [shot(prefix+str(i+1).zfill(2),*r) for i,r in enumerate(items)]
scene('label','包装与铭牌','字标与图案','内框对齐字行，短边线提示平行。保留图案两端。','原片逐字能读，侧面可判断刻痕与平面印刷。',build('P',[
('定位','先保留物体两个转角和标牌。','标牌可定位到具体一面。','edge'),
('正拍','与标牌平行，让字行落在框内。','原尺寸能读出首尾字符、点和横线。','label','reference'),
('左斜','向左平移，观察笔画边缘。','高光离开字面，保留一个转角。','label','reference'),
('右斜','换到右侧，看边缘有没有凸起。','两边读数冲突时标记待核。','label','reference')]),['硬表面与铭牌','重复纹样与平面'])
scene('relief','浅纹与织物','衣褶或雕纹','十字标定位，箭头只指灯的位置。相机和物体保持不动。','不同光向下暗边换侧，可区分阴影和色纹。',build('R',[
('柔光定位','固定相机，先拍一张柔光参考。','保留相邻结构，选一处清楚的交点。','anchor','reference')]+[(s+'侧斜光','只移灯到'+s+'侧，保持定位点不动。','看同一条沟的明暗是否随光向变化。相机动过则重开组。','lamp'+d,'light') for s,d in [('左','L'),('右','R'),('上','U'),('下','D')]]),['深色雕像与浮雕','织物与毛绒'])
scene('glass','透明与亮面','透明罩与内件','两条短边提示观察区。保留壳的外缘和内部遮挡。','至少能分清轮廓与移动高光。不能确认壳厚时标未知。',build('G',[
('普通光','先拍完整轮廓，保留支撑点。','边缘亮部有层次。','edge','reference'),
('暗底','固定手机，换暗底看亮边。','深浅背景之间保留同一外壳边。','glass','light'),
('亮底','保持同机位，换亮底看暗边。','看清内件与外壳。无法换底就说明原因。','glass','light'),
('侧斜观察','向一侧平移，让高光移开罩沿。','区别移动高光和结构，侧视记录厚度。','glass','reference')]),['透明与半透明','高光与金属'])
scene('macro','微小零件','扣件与细齿','定位框保留两端。近中远指焦平面，需由使用者主动控制。','能数齿并确定厚度。多焦平面只算一个机位。',build('D',[
('带尺定位','刻度尺贴近同一平面，拍全零件。','清晰端点可量取，保留上下文。','edge','reference')]+[(s+'焦平面','固定支架，检查'+s+'处纹路。','若机型无法手动调焦，后退至能合焦，跳过无效重复。','detail','reference') for s in '近中远']+[('侧斜厚度','移动手机，从侧斜拍清边缘。','边缘厚度和间隙可见。','detail','reference')]),['微小部件'])
scene('space','家具与房间','展柜与墙角','竖线用于参照，保留前一帧的共同地标。走动时先看路。','前后两段接得上，接地点、两条尺度和起点闭环可核。',build('S',[
('标记起点','站稳后拍门口与第一处地标。','记起点和两条不同方向的实测长度。','vertical'),
('沿边平移','横移一步，停稳后保留前一处地标。','前后两帧有共同边角，不能只转手机。','overlap'),
('转角衔接','让转角两侧同时入画。','相邻两段各保留独立的真实特征。','vertical'),
('接触与连接','降低机位，看清柜脚和墙缝。','能判断是否接地、靠墙，必要时另补连接件。','detail','reference'),
('回到起点','从新位置再次拍到最初地标。','确认路线闭合，有缺口时返回对应段。','overlap')]),['大型家具与场景'])
alltags=rows('题材采样表.csv')
assert sorted(t for sc in sets for t in sc['tags'])==sorted(t['类型'] for t in alltags)
payload=dict(version='guide.1.0',unit='degree',measured=False,scenes=sets)
(target/'场景策略.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),'utf8')
with (target/'机位动作表.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['路线','模板','编号','主题','动作','拍后确认','提示图层','用途','计划方位°','计划俯角°'])
 for scene in sets:
  for q in scene['slots']:w.writerow([scene['id'],scene['title'],*q.values()])
print('profiles',len(sets),'tasks',sum(len(s['slots']) for s in sets),'tags',len(alltags))
