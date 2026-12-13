"""Counterfactual data pairs on version 5. Same weak observable, different required readout."""
from pathlib import Path
import csv,datetime as dt,hashlib,json,math
D=Path(__file__).resolve().parent
f=D.parent/'framework/v5.csv'
known={r['id'] for r in csv.DictReader(f.open(encoding='utf-8-sig'))}
events=[]; examples=[]
def check(name,fields,how,good,bad,old,new):
    assert set(fields.split())<=known
    assert old(good)==old(bad) and new(good)!=new(bad),name
    examples.append([name,fields,how,'无'])
    events.append(dict(case=name,indistinguishable=old(good),expected=new(good),wrong=new(bad)))
check('音乐盒五颗灯珠按相同节拍沿相反方向追逐','N07 L07 A07','比较相邻灯到达的有向次序，亮灯总数不能给方向',[0,1,2,3,4],[0,4,3,2,1],sorted,lambda x:[(b-a)%5 for a,b in zip(x,x[1:])])
check('同色的地铁导视凸点换成平面油墨','C08 L04 P11','正视色样相同，按给定毫米深度截线检查点的浮凸峰值',[(40,0),(180,1),(40,0)],[(40,0),(180,0),(40,0)],lambda x:[v for v,h in x],lambda x:max(h for v,h in x))
check('冰淇淋筒顶装饰被替换，别的同款实例仍保留','E09 B04 N11','以底托印号追踪两个装饰物，配准前后两帧再确认移位',[('a',1),('b',2)],[('a',2),('b',1)],lambda x:sorted(v for k,v in x),dict)
check('红色土样在偏红棚灯下与另一干燥色样的成像相同','G06 A06 G07','简化线性色模型中同一乘积有两个分解。换已知中性光观察，不凭颜色定干湿',(.6,.5),(.3,1),lambda x:x[0]*x[1],lambda x:x[0])
check('布艺靠垫回弹曲线同一压入量有两个厚度','N08 J04 N03','按加载和卸载方向分别读同一位置的厚度，比较整圈',[(0,10),(1,7),(2,6),(1,8),(0,10)],[(0,10),(1,7),(2,6),(1,7),(0,10)],lambda x:[x[0],x[2],x[-1]],lambda x:x[3][1]-x[1][1])
check('曲面招牌同一单词能复制但反面笔画镜像错误','D06 L02 L11','同时查逻辑文字和背面局部有向基底，渲染方向不能由字符串代替',('abc',1),('abc',-1),lambda x:x[0],lambda x:x[1])
check('植物延时记录新叶在旧叶脱落时顶替同一位置','N04 B04 K06','对照叶柄连接而非只查每帧叶片数，旧叶离开与新叶出现分别记',[['j','k'],['j','m']],[['j','k'],['j','k']],lambda x:list(map(len,x)),lambda x:len(set(x[0])&set(x[1])))
check('竖向岩芯样本上下倒放仍显示相同比例的三种岩层','A04 E04 D08','将钻取深度方向映射到标尺，再查层序和界面位置','aabbccc','cccbbaa',sorted,lambda x:x.index('b'))
check('藤编罩灯透过方孔看背景生成的深度图错取罩面','D04 P13 I05','把孔命中和丝条命中分开，按给定背景层检查深度值',[(0,6),(1,2)],[(0,2),(1,2)],lambda x:[mask for mask,z in x],lambda x:[z for mask,z in x if mask==0])
check('不规则梯田地形只在已知航线下吻合','P15 A03 A11','给定高程剖面，留出整条独立横向测线，不能拿同轨多次拍摄验收',[2,2,2,2,2],[2,3,2,1,2],lambda x:x[::2],lambda x:x[1::2])
with (D/'round5.csv').open('w',encoding='utf-8-sig',newline='') as dst:
    w=csv.writer(dst);w.writerow(['case','ids','how','gap']);w.writerows(examples)
(D/'round5.json').write_text(json.dumps(dict(time=dt.datetime.now(dt.timezone.utc).isoformat(),sha=hashlib.sha256(f.read_bytes()).hexdigest(),cases=events),ensure_ascii=False,indent=2),'utf8')
print('PASS',len(events))
