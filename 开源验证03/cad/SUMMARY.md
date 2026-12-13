# 一次点击能否找到原来的 CAD 面

**产品名、面名、面颜色和网格编号要分别核对。** 同一个封闭圆柱，产品名与三个颜色可以从 STEP 到达浏览器。面名在原生端 3/3 正确，网页接口仍返回 0/3。若把细网格的三角形区间沿用到粗网格，顶面与底面都会被判成侧面。针对本件重建匹配后，粗网格从 3/9 提高到 9/9。三个输入文件共用一个实体，不能由此推算其他零件的成功率。

[五项策略](findings.csv) · [原生读回](out/native.csv) · [浏览器 18 条射线](out/browser.csv) · [字段、区间和版本](out/browser.json) · [复跑核对](repeat.json)

## 第 1 轮 · 名称是写丢还是读丢

[上批实验](../../cad/SUMMARY.md)比较离散精度。本组依据 [OCCT 的 STEP 指南](https://github.com/Open-Cascade-SAS/OCCT/blob/master/dox/user_guides/step/step.md)与 [CadQuery 写 STEP 的源码](https://github.com/CadQuery/cadquery/blob/master/cadquery/occ_impl/exporters/assembly.py)，补测产品名、子面名与颜色。用 [write_step.py](write_step.py) 生成半径 10 mm、高 15 mm 的单实体。源部件叫 Cap-F71，顶面红、底面蓝、侧面绿。顶底侧分别命名为 zone-top、zone-bottom、zone-side。普通 STEP 路径只接收同一实体的几何，另两条路径接收带标签和样式的 XDE 文档。

| 输入 | STEP 中的业务面名 | 原生读取开关关闭 / 开启 | 网页匹配产品名 | 网页面名 | 网页的面颜色命中 |
|---|---|---|---|---|---|
| [普通几何 STEP](out/plain.step) | 0/3 | 0 / 0 | 否，读到通用名 | 0/3 | 0/6 |
| [XDE 名称和颜色](out/xde.step) | 0/3 | 0 / 0 | 是 | 0/3 | 6/6 |
| [XDE 再开子面名称写入](out/subnames.step) | 3/3 | 0 / 3 | 是 | 0/3 | 6/6 |

两个 XDE 条件均启用 SetNameMode 和 SetColorMode。差别是 `write.stepcaf.subshapes.name` 分别为 0 和 1。第三件在 ADVANCED_FACE 中可以看到三个名称。[read_step.py](read_step.py) 在新进程分别设置 `read.stepcaf.subshapes.name`，不仅数名称，还检查标签指向的确为面，以及各面的 Z 范围。这里使用进程级设置，批处理需隔离或显式恢复。

初版使用本机 Python 绑定的 Bnd_Box.Get 时，返回类型无法转换，已改为 GetZMin / GetZMax。逐个标签直接调用 FindAttribute 时出现原生访问异常，改为先检查 IsAttribute，再取名称。修订脚本和新进程复跑均通过，未追溯到绑定内部根因。

## 第 2 轮 · 浏览器导入和点击

查 [occt-import-js 的 STEP 读取与 brep_faces 说明](https://github.com/kovacsv/occt-import-js/blob/main/README.md)，实跑 [npm 0.0.23](https://www.npmjs.com/package/occt-import-js)。[check.mjs](check.mjs) 在 Chrome 内执行本地 Wasm 解析，网页只访问本机回环白名单内的文件。浏览器接收的面对象在本件只有 first、last、color。即使源 STEP 含三个有效面名，网页仍没有独立的面名字段。诊断应查接口保留了哪些数据，重复写入 STEP 不会改变本版接口。

使用 [Three.js Raycaster](https://threejs.org/docs/pages/Raycaster) 的 faceIndex 查询当前三角形落在哪个闭区间。每件用绝对偏差 0.03 mm、角度 0.35 rad 和 0.6 mm、1.25 rad 两档。分别从顶、底、侧发出三条射线。按原始逐面颜色判断是否对应源配色，使用纯 RGB 端点四舍五入后的类别。这里只测真实浏览器中的几何拾取和数据字段，没有截图、屏幕色差、性能或 GLB 中转验证。

| 网格 | 三角形数 | 侧、顶、底的编号区间 | 顶、底、侧命中编号 |
|---|---|---|---|
| 细 | 228 | 0–115，116–171，172–227 | 147、203、1 |
| 粗 | 48 | 0–25，26–36，37–47 | 36、47、0 |

粗网格的三个命中编号都落在细网格侧面区间内。因此三个文件共九次粗网格拾取只有三次正确。即便颜色和产品名完好，旧区间仍会错。

## 第 3 轮 · 重建面级身份的最小改动

1. 预处理时把源面业务名和解析边界写入[独立小表](out/zones.json)，和模型一同版本化。本件固定单位毫米、轴向 +Z，三个高度范围分别为 [15,15]、[0,0] 和 [0,15]。
2. 网页每次收到新网格，就对当前 brep_faces 的每段三角形计算高度范围。允许 0.00001 mm 数值误差，只接受唯一匹配。测试时按已知文件选择配套小表，匹配不读取颜色，普通无色 STEP 也能定位。
3. 点击时查当前区间。粗网格和细网格各 9/9 正确。实际系统要先绑定部件与文件版本，若相同高度、曲面极值未被采中或坐标轴变化，停用这种判别并改用显式来源映射，不能猜测。重排、合批和重新离散均需更新对应关系。

此法只适合当前几何特征能唯一识别各面的情况。没有必要为一个试件维护网页 CAD 内核分支。若必须把原生面名直接传到前端，优先在可信的离线转换端读出原生标签，同时产出最终网格及同步面表，另测选择、改色和邻面隔离。

## 复跑与版本

Windows x64，Python 3.13.14，cadquery-ocp-novtk 和 cadquery-ocp-proxy 均为 8.0.1.1.0，Node 24.21.0，Playwright Core 1.66.0，Chrome 159.0.8154.58，Three.js 0.187.0，occt-import-js 0.0.23。Python 包元数据为 Apache-2.0，[OCP 的上游说明](https://github.com/CadQuery/OCP)单列 OCCT 许可及例外。[occt-import-js 许可](https://github.com/kovacsv/occt-import-js/blob/main/LICENSE.md)为 LGPL-2.1，分发 Wasm 时还需查随包 OCCT 声明。[Three.js 许可](https://github.com/mrdoob/three.js/blob/dev/LICENSE)为 MIT，版本和包校验见 [package-lock.json](package-lock.json)。

从本目录执行 `python -B -S replay.py`，会另建 .replay-UTC 目录。默认复用上批 cad/.deps，优先读取此目录 .deps。Chrome 路径可通过 CHROME_BIN 指定。干净副本先执行以下安装。复跑时四个表格或 JSON 完全相同，三个 STEP 仅文件头生成时间不同。复跑脚本保留两个原始哈希，只放行这个特定时间字段的变化。浏览器版本变化也会体现在 JSON 对比中。

~~~powershell
python -B -m pip install --target .deps --only-binary=:all: cadquery-ocp-novtk==8.0.1.1.0 cadquery-ocp-proxy==8.0.1.1.0
npm ci --ignore-scripts --no-audit --no-fund
python -B -S replay.py
~~~
