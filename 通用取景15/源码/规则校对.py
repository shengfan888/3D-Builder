"""Design-time reverse index. No category dispatch or runtime dependency."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,sys
HERE=Path(__file__).resolve().parent;H=HERE.parent;root=H.parent/'固体外显研究'/'framework'
out=H/'验证'
def readcsv(path):
    return list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
def emit(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def groups(table):
    result={}
    for keys,link,why in table:
        for token in keys.split():
            first=token[0];start,*stop=map(int,token[1:].split('-'))
            for j in range(start,(stop[0] if stop else start)+1):
                code=first+f'{j:02}'
                assert code not in result,code
                result[code]=(link,why)
    return result
# A counterexample to test on each route. Multiple alternatives are deliberately retained.
index=groups([
('S01-2 S8-9 S14 S18 S22 S25 S32 S39 S59','空间·细节','若要表达内部联系，入口和转角带两边。只看局部时改贴近。'),
('S03-6 S10 S15 S31 S45 S64 S82','沿面·细节','沿连续的一面分段，保持相邻部分相同。可绕行的单件另拍。'),
('S07 S23-24 S26 S30 S33 S49 S51 S77','沿面·空间','只走现场可达处。里外用同一个固定参照衔接。'),
('S11-13 S29 S66 S75 S81','分组·受限','先确认允许记录的范围。姿势、人员或摆位变化时分组。'),
('S16-17 S20-21 S35 S63 S73-74 S78 S80','绕拍·细节','选能保持不变的一组。先交代位置，缺少的接缝、内侧另拍。'),
('S19 S27-28 S43 S50 S62 S84-86','分组·空间','只把同一状态的静态部分放在一起。变化另作参考。'),
('S34 S36-38 S40-42 S44 S46-48 S68 S79','受限','只使用已经允许的固定观察位置或现成资料。不提示移动、进入或接触。'),
('S52-54 S58 S60','沿面·细节','从稳定大形开始。重复纹理带上不重复的固定参照，变化处拆开。'),
('S55-57 S65 S76','反光·受限','水面、雾、隔层和倒影分开记录。看不到的外形留空。'),
('S61 S67 S69-72 S83','边界','先确认有无可见实物与可达视点。没有依据时只留来源和可见范围。'),
('O01-10 O26 O28 O36 O38','分组·细节','姿势、丝毛、柔性形态或受力一变就另组。用静态定位照描述局部。'),
('O11-15 O37 O57-59 O61','绕拍·细节','看整体与缝隙，换高度前先看有没有露出新表面。若晃动先停。'),
('O16 O27 O33-35 O65-69','沿面·细节','可接成一面的部分用相邻段。线、字、细孔另拍正面与斜侧。'),
('O17 O21-25 O29-32 O39-42 O45-46 O50 O53 O55-56 O70 O73 O75','绕拍·细节','保持物体不动。能绕几面拍几面，挡住的部位用近照确认。'),
('O18-19 O71-72','细节·分组','远处交代范围，近处记录纹理或缺口。松散或正在变化时不强求一致。'),
('O20 O63','边界','远距离、视点不可达或持续运动时只留可见投影和时间。'),
('O43 O48-49','反光·细节','移动亮斑与固定边缘要区分。显示内容单列，不由透明外观推断厚度。'),
('O44 O52 O74','分组·细节','记录静止的连接位置。开合前后各一组，不下达操作物体的要求。'),
('O47 O51 O54 O60 O62 O64','受限·沿面','沿已允许的视点分段观察静止部分，不要求接近、触碰、攀高或倒走。'),
('C01-8 C44-46 C58-59','分组','先区分相机变化和内容变化。持续运动只留过程资料。'),
('C09-17 C22 C27-32','分组·细节','连接关系或露出面改变后另起一组。能对上时补连接照。'),
('C18-21 C23-26 C33-43','分组','柔性、散体及生长状态按时刻分组，不能用后拍的形状填早期缺口。'),
('C47-52 C57','细节·分组','纹样、附着或磨损分状态对照。同位置和近照优先。'),
('C53-56 C61-63','反光·分组','换光、亮斑或发光内容独立记录，避免将外观变化写成几何。'),
('C60 C64 C68','细节·沿面','遮挡换位置。视域和距离变化较大时在中间留一张。'),
('C65-67 C69','边界','模糊、频闪、剪辑或时间缺口先检查原片。看不清、接不上就保留未知。')
])
feature=groups([
('A01 A09 A11 B04-5 B09 J08 K08 L09 M09 N10 P07-9 P11-15 Q05-9','核查来源','来源与用途另记。不能从单张照片补出身份、功能、精度或不可见状态。'),
('A02 A08 A10 A12 C08 C11 D04 D09 E02 E06 F06 H01-10 J07 K03-4 L01-6 L10-11 M02-6 P01-3','局部','先留所在位置，靠近时保留周围。原片检查最小细节，斜侧分辨凹凸。'),
('A03-5 B01-3 B06-8 C01-7 C09-10 C12 D01-3 D05-8 D10 E01 E03-5 E08-10 F01-5 F07-10 J02 K01-2 K05 K07 K09 M01 M07-8 Q01-4','位置与形状','先看整体与相邻关系。按实际可达范围绕拍或分段，遮挡再换高度。'),
('A06 G01-8 I01-13 J01 J03 J09 L08 P05-6','外观参考','光照和材料分开看。同一位置留基准；反射、高光和透射单列。'),
('A07 E07 H11 J04-6 K06 L07 N01-9 N11-12 P04','状态','移动、替换、变形、显示或光线变化时，核对时间并拆组。'),
('P10','停止条件','按交付需要选择必拍部位，时间或可达条件不允许时留缺口。')
])
routes=readcsv(root/'routes.csv');features=readcsv(root/'features.csv')
assert set(index)=={r['key'].split('.')[1] for r in routes}
assert set(feature)=={r['id'] for r in features},(set(feature)^{r['id'] for r in features})
uses=defaultdict(list)
linked=[]
for r in routes:
    code=r['key'].split('.')[1];where,reason=index[code]
    ids=r['feature_ids'].split()
    assert set(ids)<=set(feature)
    for id in ids:uses[id].append(code)
    linked.append(dict(原编号=r['key'],研究条目=r['title'],可考虑的办法=where,需要检查的条件=reason,关联特征=r['feature_ids'],原复核问题=r['first_check'],范围='设计复核，非实拍验证'))
emit('场景物体变化索引.csv',linked)
emit('外显特征索引.csv',[dict(特征编号=k['id'],原分类=k['domain'],观察项=k['name'],处理方向=feature[k['id']][0],建议=feature[k['id']][1].replace('；','。'),复核=k['verify'],关联编号=' '.join(uses[k['id']])) for k in features])
print('review',Counter(x['key'].split('.')[0] for x in routes),len(features))
shots=json.loads((HERE/'拍法.json').read_text(encoding='utf8'))
sheets=[]
for r in shots['routes']:
    for step,(t,h,p,view) in enumerate(r['steps']):
        sheets.append(dict(拍法=r['title'],适用条件=r['when'],步骤=step+1,动作=t,主提示=h,说明=p,辅助=view,可选='是' if (r['key']=='around' and step>=4 or r['key']=='detail' and step>=3) else '否'))
emit('动作和提示.csv',sheets)

