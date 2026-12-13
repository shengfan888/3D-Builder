from pathlib import Path
import json,csv,base64,hashlib
root=Path(__file__).resolve().parents[1];old=root.parent/'拍摄与转译09';out=root/'结果'
def table(name):
 with (old/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
# One table powers the field guide and the shareable data sheet.
types=[
['套组手办','主角、两件小像、底座','整组不动拍低位和高位，另拍关键部位。能安全分件时，整组拍完再逐件拍。','面部正侧、飘带连接、手和袖的空隙、两只鞋底、蓝发眼妆、透明罩边。','部件数量与左右、谁挡住谁、脚跟是否接触底座。','低位一圈无法补足头顶、袖底和背篮。'],
['深色雕像与浮雕','黑色羽翼、龙鳞、衣褶、石雕','大面积柔光，检查暗部不过黑。加两组高低斜视，让沟底从不同方向露出来。','相机固定，另拍左、右、上、下四个斜光方向，保留一张原柔光。','斜光换向时阴影换侧，灰模上是否真有凹槽。','扫光图分开存。四方向只作凹凸判断，定量法线还需校准与更多光向。'],
['硬表面与铭牌','工具、电子产品、键帽','全景保留棱角。六个主方向补近平行视图和斜角，量两条互不平行的长度。','铭牌、按钮、接口、散热孔分别正对拍，另拍两侧斜视。','逐字核对型号，孔的数量、倒角和深度分别检查。','印刷走高清贴图。凹字、孔洞和浮雕要查看侧面。'],
['薄片与镂空','眼镜框、飘带、网架、叶片','用有反差的背景。正反面和边缘各拍一组，接近重叠的位置缩小步距。','沿连接处拍左右弧线，补一张能同时看到前后两层的侧斜照。','端点连续，穿孔看得通，片与片之间保留空气。','窄缝易被分割或补洞封死，线条不要依赖超分猜测。'],
['透明与半透明','头罩、玻璃、亚克力','固定相机和物体，分别换暗、亮底。大柔光与两侧黑卡勾轮廓，补高、低斜视。','拍罩沿厚度、折射边、内件。若能安全拆分，独立拍内件与外壳并保留装配照。','外轮廓、壳厚、内部遮挡、反射分别验收。','不同背景分批。光斑和折射不能当作稳定匹配点，手机深度只作候选。'],
['高光与金属','亮漆玩具、表壳、金属器皿','用大面积柔光面压小硬高光，固定环境，记录轮廓和已知尺寸。','固定机位另拍反射条移动的参考。非金属表面可试交叉偏振并保留普通照。','几何边界固定，移动的高光单独作为材质证据。','镜面金属仍可能反射整个环境，不保证偏振或普通深度有效。'],
['白色或弱纹理','白瓷、纯色塑料、光滑外壳','用有反差的哑光背景和同物坐标的标记卡。轮廓、对称轴、多方向尺寸优先。','浅刻线补斜光。曲率变化处加有重叠的近照。','对称轴、边缘曲率、底圈直径和开口宽度。','标记帮助解算相机，无法为光滑表面生成真实细节。'],
['织物与毛绒','服饰、毛绒玩具、绳编','固定形态，停风。整件环绕后分别拍接缝、褶皱和带尺度的小块纹理。','柔光正拍花纹，再用低角度侧光拍织纹方向。','大褶皱看几何，细纤维看颜色、法线和透明边。','换姿态另起一组，避免把运动的纤维融合到同一表面。'],
['微小部件','首饰、扣件、模型零件','先带参照尺拍定位照，再用稳定支架近拍。对焦困难时主动后退，确保真正合焦。','同机位分近、中、远焦平面，保留原帧，再补两个偏角。','刻度、齿数、厚度和前后关系能独立确认。','焦点堆栈只改善同角度景深，堆栈图与原片不要重复计入机位。'],
['大型家具与场景','椅子、陈列柜、房间','固定环境，分高度平移拍摄。门口、转角和每段交接处保留共同地标和尺度。','连接处、底面、把手、抽屉缝另拍。大片墙地的材质单独正拍。','尺寸、接触地面、直角、重复结构数量与闭环。','房间不要套用转台。镜子、窗外、人和屏幕变化区域单独处理。'],
['天然不规则表面','石块、树皮、木雕、干燥果实','先拍可见整体，纹理区跨角度重叠。需翻面时保留连接两批的侧面特征。','凹洞、裂缝、表皮斑纹与尺度卡同框，增加洞口斜向视线。','区分平面色斑、真实裂缝、缺口与阴影。','底面缺失要标注，翻面后更换姿态编号。'],
['重复纹样与平面','包装、书脊、格栅、瓦片','正对拍完整图案，带尺度拍边缘与转角，另拍斜视。画面里保留至少一处不重复的参照。','重复单元留出上下文。拍清行列终点、每个缺口和文字方向。','行列数、字形、间距、重复相位和图案接缝。','重复花纹容易匹配错位。平面图案优先纹理，实孔另做几何。']]
with (out/'题材采样表.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['类型','例子','整体','局部与光照','验收','常见错误']);w.writerows(types)
labels=['透明罩侧面','正背与飘带','蓝发一侧','蓝发侧前','高位 · 伸手与肩甲','高位 · 后跟与篮口','高位 · 带根与背发','高位 · 左袖与底座','主角双眼与发际','主角侧脸与发尾','蓝发眼妆与耳机','罩沿正面和内件','罩沿侧前与耳朵','脚跟与背篮','留验 · 蓝发侧前','留验 · 透明罩侧后']
def steps(name):return [[v['机位'],v['方位度'],v['俯角度'],v['拍法'],v['检查'],v['文件名建议']] for v in table(name)]
small=steps('补拍16张清单');large=steps('扫描72张清单')
assert len(large)==72 and len(small)==len(labels)
for k,q in zip(labels,small):q.append(k)
for q in large:
 q[3]='先试拍，放大确认细节。整件和标记都入画，主体边缘留余量。转台模式可另拍空背景供分割用。' if q[0].endswith('01') else '绕主体移步或将转台转过一格，保持同一高度和距离，停稳再拍。'
 q[4]='相邻视角检查同一块表面是否有约七成重叠，遮挡处补拍过渡。'
 q.append('方位 '+q[1]+'°')
data=dict(types=types,small=small,large=large)
original=Path(json.loads((root/'cache/index.json').read_text('utf8'))[9]['path'])
b=original.read_bytes()
assert hashlib.sha256(b).hexdigest()==json.loads((root/'cache/index.json').read_text('utf8'))[9]['hash']
css=(old/'随身手册.html').read_text('utf8').split('<style>')[1].split('a:hover')[0]
page=root/'src/field.html'
if page.exists():
 html=page.read_text('utf8').replace('/*BASE*/',css).replace('/*DATA*/',json.dumps(data,ensure_ascii=False)).replace('<!--IMAGE-->','<img src="data:image/jpeg;base64,'+base64.b64encode(b).decode()+'" alt="三件手办在黑红底座上的正面原片">')
 import subprocess
 cache=root/'cache';(cache/'figure.css').write_text(css,'utf8')
 work=cache/'field.html';work.write_text(html,'utf8')
 tool=Path.home()/'.agents/skills/frontend-taste/scripts/inline.mjs'
 if tool.is_file():
  subprocess.run(['node',str(tool),str(work),'--strict-offline','-o',str(out/'手机采样手册.html')],check=True)
 else:
  (out/'手机采样手册.html').write_text(html.replace('<link rel="stylesheet" href="figure.css">','<style>'+css+'</style>'),'utf8')
print(len(types),len(small),len(large))
