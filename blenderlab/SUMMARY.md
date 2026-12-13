# 编辑、保存、导出，哪一步第一次变了

本组使用独立设计的带孔板。板面朝 Blender −Y，输出 glTF 后朝 +Z。它和 [60 毫米小试块](../geometry/SUMMARY.md)是两件物体，勿共用探点、缩放或验收阈值。

## 可编辑源和发布副本

源文件（本地生成）内有 4 个布尔修改器，隐藏的切割体生成一个中孔和三道浅槽。另有两枚蓝色标记、交互空节点和业务字段。只选中主板。[保存前](out/before_save.json)原始网格有 6 个面，无孔无槽。求值后有 72 个多边形，孔槽均在。[新进程重开](out/reopened.json)仍然正确。额外放入的零引用材质消失，设置 fake user 的材质仍在。若要保留未使用的色板，需要专门检查其存续。

对同一份源文件，固定可见范围和 Y 向上，逐项开关三个因素。所有 8 次操作返回 FINISHED。Blender 重导入和 Three.js 读取同一批文件，八项判断相符。条件在各组之间重叠。

| 自变量 | 实测影响 | 操作建议 |
|---|---|---|
| export_apply 关闭 | 4 组都没有中孔和槽 | 本板只在发布时应用修改器，源文件保留编辑能力 |
| use_selection 开启 | 4 组均缺标记和热点 | 根据明确的交付对象名单选择，复核隐藏辅助体 |
| export_extras 关闭 | 4 组均缺主板 part_id | 把业务属性写入交付约定并从 GLB 读取 |
| 应用修改器、导出可见集、保留属性 | [applied.glb](out/applied.glb) 为唯一全过的配置 | 这是此样件的有效组合，尤其不能据此默认应用骨骼或形态键相关修改器 |

[导出实参](out/export_jobs.csv) · [回读结果](out/roundtrip.csv) · [网页复核](../web/reports/blender.csv)。主板沿法线取边界、孔心、槽中心三点，共五条射线。固定点只检验指定位置。初试的属性检查仅查主板，完整的多对象检查另见[后处理](../web/SUMMARY.md)和[双 Agent 检验](../trials/SUMMARY.md)。

## 七项执行对照

[操作数据](out/controls.csv)和[脚本](probe.py)保留了复现方法。修改共享材质的视口颜色连带改变了另一标记，复制材质后隔离成功。模拟上次已成功但没有收到回执，相对平移重试两次走了 0.10，写绝对位置或先回读再补做均停在 0.05。选择错误时操作仍返回 FINISHED，按唯一 part_id 定位后正确。这些是确定性故障注入，不表示某个 Agent 在真实网络中一定会重试。

## 几何交叉测试

[102 份小试块](out/geometry_cross.csv)按米和毫米及导入轴变换转换后，用 Blender 的 BVH 射线复查。与独立算法在同一批 40,596 个位置的判断差异为 0。对同一 1,110 三角面母版跑[14 种减面](out/blender_decimation.csv)，COLLAPSE 比例 0.25 得 276 面、0 点偏离，约 0.164 得 182 面、24 点偏离，均在小孔。DISSOLVE 12°、25°、50° 依次为 0、1、37 点偏离。按孔径和局部结果选参数，不能据此为所有模型指定统一比例。

## 材质可移植性

[Cycles 脚本](materials.py)将基色烘到 128×128，比较导出前与重新导入后的 4×4 格中心。判据是每点最大通道差小于 0.03。[浏览器脚本](material_browser.mjs)用无光照材质隔离底色，以红蓝优势通道判断类别，两端指标不同。

| 方案 | Blender 回读 | Chrome WebGL 读色 |
|---|---|---|
| 纯色正控 | 16/16 | 16/16 |
| 程序棋盘直接导出 | 0/16 | 0/16，白底 |
| 同图案烘成纹理 | 16/16，最大通道差 0.0157 | 16/16 |

[图案结果](out/materials/patterns.csv) · [透明参数](out/materials/transparency.csv) · [网页原始读数](out/materials/chrome.json)。独立 Glass BSDF 路径未传出有效透射因子或 IOR 字段，Principled 的透射 1 和 IOR 1.46 被保留。仅把 alpha 设为 0.3 得 BLEND 且透射为 0。这里检查参数传递，透明罩厚度、折射外观、遮挡顺序和真机代价均未验收。

## 环境及操作

Windows x64，Blender 4.5.5 LTS，后台工厂设置，关闭自动执行，3 线程。[探测可用镜像](logs/endpoints.txt)后，[主站探测遇到 403，另三份镜像校验值相同](logs/archive_probe.txt)。核对[下载件](logs/get_blender.log)及[版本](logs/version.txt)。脚本固定归档 SHA-256。下列为从根目录执行的操作，后两步分别要求已有 geometry/artifacts、web/node_modules。重建请用工作副本，原始输出同名。

~~~powershell
python blenderlab/get_blender.py
python blenderlab/run.py
Push-Location blenderlab
python -c "from run import run; run('cross',False,'cross.py',[])"
python -c "from run import run; run('materials',False,'materials.py',[])"
Pop-Location
Push-Location web
node ../blenderlab/material_browser.mjs
Pop-Location
~~~

[运行器](run.py)记录命令、UTC、返回码和分步耗时。[日志](logs)中两次 cross 分别覆盖首轮 56 条与扩展后的 102 条。对重放优先使用[隔离入口](../replay/SUMMARY.md)。
