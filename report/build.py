"""Build self-contained report from batch 01 evidence. Python stdlib only."""
import base64, csv, io, json, hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parent
tables=[
("导出 · 浏览器读回","web/reports/blender.csv","对同一个含四个布尔修改器的可编辑源文件，切换应用修改器、仅选中、额外属性三个开关。accepted 表示中孔、三槽、双点、热点及主板 ID 全部保留。"),
("导出 · Blender 回读","blenderlab/out/roundtrip.csv","源文件和发布件的坐标方向不同。负 Y 为原板面朝向，孔以射线穿过判定，槽以命中深度判定。"),
("执行 · 选错、重试和串改","blenderlab/out/controls.csv","target 表示目标状态正确，protected 表示其他标记受保护。故意错误的操作用于测试检测能力。"),
("输入 · 截图配准","vision/results/registration.csv","图 7 与图 6 分别作候选来源和错图对照。stretch_pct 是横向相对纵向拉伸百分比。"),
("输入 · 两两匹配","vision/results/pairs.csv","ORB 和 SIFT 比较全图与主体区域。F_inside 只计算双方均位于粗主体区域的几何内点。"),
("输入 · 已知视差","vision/results/synthetic.csv","300 个已知三维点。关注相对深度误差在 10% 内的点数，不要只看内点数。"),
("相机 · 投影条件","projection/cases.csv","合成宽度 240 mm。hold_rms_px 为两个未参与拟合角度的合并误差。"),
("相机 · 加噪复测","projection/noise.csv","每种方案 20 个种子，同一合成对象多次扰动。"),
("重建 · 首轮","sparse/trial/runs.csv","control 为已知对应关系的合成正控。实拍四视角没有产生三视图支持的点。"),
("重建 · 双因素补测","sparse/trial/factorial.csv","allow_two 表示允许双视图轨迹。all_roi 与 all_right_corner 统计观测两端都在粗主体或背景区域的三维点。"),
("几何 · 母版与简化","geometry/results.csv","misses 是 398 点中未满足要求的数量。combined_pass 另要求全局指标和拓扑通过。"),
("几何 · 同预算追加","geometry/followup.csv","同时看实际三角面数、预算是否达到和局部偏差。重复输出要按 SHA-256 去重。"),
("几何 · 自动补洞","geometry/repair.csv","同一个开口用于两种不同的交付意图。"),
("几何 · 球体减面","geometry/sphere.csv","规则球体作对照，未检查局部特征。"),
("几何 · Blender 减面","blenderlab/out/blender_decimation.csv","COLLAPSE 的参数是保留比例，DISSOLVE 使用角度。"),
("几何 · 跨软件复核","blenderlab/out/geometry_cross.csv","Blender 复核每份 GLB。flips 记录同一批探点上两种判定的分歧数。"),
("CAD · STEP 与网格","cad/out/cad.csv","lin_mm 为线性偏差，angle_rad 为角度偏差。12 对样件，另含 3 次缓存测试。"),
("CAD · 缓存顺序","cad/out/cache_repeat.csv","按表内顺序执行。fresh 表示是否明确清除已缓存的三角剖分。"),
("材质 · 程序图案","blenderlab/out/materials/patterns.csv","同一 UV 棋盘格。对原始和重导入后的 16 个中心点，最大通道误差小于 0.03 计作匹配。"),
("材质 · 透明参数","blenderlab/out/materials/transparency.csv","透射权重 transmission、折射率 ior、透明度 alpha 分开查。未验证物理外观。"),
("贴图 · 编码与尺寸","texture/results.csv","size 为缩小后的占屏宽度。dot_l、dot_r 和 extra_line 为局部对比，36 灰阶是本实验示例线。"),
("贴图 · 亚像素位置","texture/phase.csv","64 像素宽。移动原图 1 像素相当于改变展示位置 1/8 像素。"),
("网页 · 双柜点击","web/reports/browser.csv","必须同时满足单独改色和业务标识、热点位置的约定。混有刻意缺解码器和热点错位的负控。"),
("网页 · 双浏览器复测","web/reports/repeat.csv","功能差异留空表示不变。截图一致字段留空表示缺图不可比。Chrome 与 Edge 均为 Chromium 软件渲染。"),
("网页 · 压缩与精度","web/reports/post.csv","maxErr 单位为米，仅覆盖四个局部探点。strict 是原来的 0.01 mm 标准，另列 1 mm 情景。measured=false 时无局部读数。"),
("网页 · 侧光看细槽","web/visibility/results.csv","角度为度，full_over8 是至少一通道相差达到 8 的像素数，fine_over8 限定细槽区域。"),
("网页 · 正光看细槽","web/visibility/cross/results.csv","样件与侧光组一致，换成正光预设。均无投影。"),
("Agent · 两组交付","trials/independent.csv","两个独立上下文，各做一次。检查器重开源工程及 GLB。颜色为线性 RGB。")
]
for name in ['fix','webgl']:
    if (R/('texture/'+name+'.csv')).exists():
        tables.append(('贴图 · '+('补强对照' if name=='fix' else 'WebGL 复验'),'texture/'+name+'.csv','仅用于合成标靶。详见 texture/SUMMARY.md。'))
panels=[
('孔槽','同一份源文件，导出时孔槽消失','web/screens/oblique/full_shadow.png','未应用修改器 · 孔槽丢失','web/screens/oblique/applied_shadow.png','应用修改器 · 孔槽保留','两个文件都能加载。两图用同一斜视机位和侧光。源文件重开正常，差异出现在发布副本。','web/reports/blender.csv'),
('换色','点选左门，右门也跟着变色','web/screens/source_shared.png','直接修改共用材质 · 两扇门都改变','web/screens/source_clone.png','复制命中对象的材质 · 只有左门改变','两个独立对象可以共享几何。需要单独改色时要隔离可变材质。GPU 实例合并后还需要独立的实例映射。','web/reports/browser.csv'),
('热点','两张截图完全相同，热点却已经丢失','web/screens/source_clone.png','原模型 · 点击和热点均正确','web/screens/prune_clone.png','清理空节点后 · 门能点击，热点缺失','两张 PNG 的 SHA-256 相同。另一个故意移错热点的版本也一样。要从发布件读取热点 ID 和世界坐标。','web/reports/browser.csv'),
('材质','程序棋盘在网页上变白','blenderlab/out/materials/direct_procedural_chrome.png','程序节点直接导出 · 0 / 16 格匹配','blenderlab/out/materials/baked_texture_chrome.png','先烘焙为贴图 · 16 / 16 格匹配','浏览器用无光照材质测试红蓝分类。Blender 重新导入后也检查了颜色通道。此处未检验光泽、透射或真实灯光。','blenderlab/out/materials/patterns.csv'),
('双点','少一枚圆点，整张图的平均差只有 0.029','texture/out/reference_png.png','完整标靶 · 两点和非对称细线','texture/out/omit_png.png','故意漏掉右点 · 局部检查拦截','差值按 0 至 255 计。两张都是 512 像素无损文件。完整标靶经过 JPEG 95 编码，平均误差更大，两个点却都保住了。','texture/results.csv'),
('两位 Agent','两件交付都合格，红色却不相同','trials/A_web.png','仅交付要求 · 线性 RGB 为 1, 0, 0','trials/B_web.png','附加检查卡 · 线性 RGB 为 0.8, 0.035, 0.035','目标只写了红色。两组蓝点、孔槽和热点均按要求保留。每种条件只试了一次，不能据此推断提示词优劣。','trials/independent.csv')]
def datauri(file):
    return "data:image/png;base64,"+base64.b64encode((R/file).read_bytes()).decode()
sets=[]
for title,path,hint in tables:
    content=(R/path).read_bytes()
    rows=list(csv.reader(io.StringIO(content.decode('utf-8-sig'))))
    assert len(rows)>1 and all(len(row)==len(rows[0]) for row in rows)
    sets.append(dict(title=title,path=path,hint=hint,rows=rows,raw=base64.b64encode(content).decode(),sha=hashlib.sha256(content).hexdigest()))
data=dict(tables=sets,pairs=panels,images={p[i]:datauri(p[i]) for p in panels for i in (2,4)})
template=(D/'template.html').read_text(encoding='utf-8')
out=template.replace('@@STYLE@@',(D/'ui.css').read_text(encoding='utf-8')).replace('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
(R/'实验结果.html').write_text(out,encoding='utf-8')
print('datasets',len(sets),'panels',len(panels),'bytes',len(out.encode('utf8')))
