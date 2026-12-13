# 交接实测 · 哪个环节第一次不再满足要求

[22 条取舍](findings.csv) ｜ [网页逐帧读数](trial4/browser.json) ｜ [真实开源检查器对照](upstream1/rows.json) ｜ [独立复核脚本](../skill/inspect-3d-handoff/scripts/check.py)

本机 Windows、Blender 4.5.5 LTS、Three.js r187、Chrome 159 软件 WebGL2、gltfpack 1.3.0、Node 24.21、Python 3.13、OpenUSD 26.11。试件由前批孔槽板、新建的伸缩条和纯色卡组成。板用于测孔槽和标识，伸缩条独立于板，二者没有耦合形变。这些是已知正确答案的诊断件。前批的用户实拍由采集支线另作分析。

## 1 · 先分清修改器与形态键作用在哪个对象

[源试件搭建](blender.py)在只读前批板的场景中增加独立网格。母版有 4 个布尔修改器和一对基形、目标形。另开进程重读母版，再用 [Three.js 读回](measure.mjs)。板边 z=0.11、中心射线不命中、三道槽底 z=0.07，各有 0.0001 世界单位误差预算。四个对象 ID 及一个 action 热点必须各出现一次。伸缩条以世界最右 x 为判据，容差 0.001，约为满行程的 0.25%。阈值仅为试件约定。

| 已对齐首帧 | 孔槽 | 动作 | 处理 |
|---|---|---|---|
| 不应用且没有先求值 | 丢失 | 通过 | 静态板仍是基础网格 |
| 全局应用，形态键对象本身无修改器 | 通过 | 通过 | 此例可直接采用 |
| 仅副本静态板求值，关闭全局应用 | 通过 | 通过 | 只操作无键且仅有布尔的指定静态件 |
| 形态键与细分在同一对象 | 另件 | 全局应用丢双键 | 转[同体叠加试验](../authoring/SUMMARY.md)，先验证求值后顶点对应，再查混合与中间态 |

[glTF 导出器](https://github.com/KhronosGroup/glTF-Blender-IO)本机版本的 __init__.py 第 646–650 行警告应用修改器会影响形态键。它提示了风险，不能据此断言整个工程中所有键都会消失。求值副本须保留业务字段和 UV，参见 [new_from_object 接口](https://docs.blender.org/api/4.4/bpy.types.BlendDataMeshes.html)，本地以 4.5.5 结果为准。

## 2 · 时间原点和采样率会两次改变结果

[初轮](trial1/export.json)只看进程和文件。[第二轮](trial2/browser.json)增加浏览器 5 个时刻，所有输出都没同时过形体、动作和标识。首帧在 1/24 秒，末帧 25/24 秒，网页按 0 秒起播。核对源约定后仅打开 export_anim_slide_to_zero，最大误差由 0.049537 降至约 0.000000386。多条轨道故意使用不同起点时要保留原相位。禁用动画或禁用形态键作为反例。

[第三轮](trial3/browser.json)增加压缩频率。[第四轮](trial4/browser.json)把相同对照扩大至 25 个源帧，[第五轮](trial5/browser.json)重做。两次 17 行动画与几何记录含 GLB 摘要逐项一致。网页按 t=(帧号−1)/24 播放一次，末端保持，用变形后的顶点乘世界矩阵。母版值保留六位小数，按 [逐帧记录](frames1/results.json)核对。这里的时间范围和误差不能套用到任意视频。

| 从同一归零母版副本出发 | GLB 字节 | 5 时刻最大偏差 | 25 帧最大偏差 | 超限帧 | 标识 |
|---|---:|---:|---:|---:|---|
| 默认打包 | 42528 | 0.000022 | 0.001932 | 12 | 丢失 |
| 保护标识，默认 30 Hz | 21344 | 0.000015 | 0.001943 | 12 | 保留 |
| 保护并 -af 24 | 21332 | 0.000797 | 0.000797 | 0 | 保留 |
| 保护并 -af 0 | 21332 | 0.000797 | 0.000797 | 0 | 保留 |
| 保护并 -af 120 | 21612 | 0.000797 | 0.000797 | 0 | 保留 |

保护组同时用 -kn -ke -km -vp 16 -cc。只在保护组之间归因于 -af。默认组改变多项，不能将其体积差归到单个开关。[上游版本说明](https://github.com/zeux/meshoptimizer/releases)提到允许禁用重采样。相同大小的 24 和 0 输出哈希不同。建议本例交付 [keep24.glb](trial4/keep24.glb)，清楚表达 24 fps，要求配置解码器。子帧接触、穿插和事件需另外检验。

## 3 · 三种不同的“能打开”

- [纯色材质的六次浏览器读回](trial4/swatch.json)中，外链 .blend 自身哈希不变，换图、移除图后分别由红变绿、变白。丢图时贴图数为零，六次都返回 FINISHED。打包件始终红。单图才用当前的简化依赖摘要。多库、多块纹理、序列与缓存须查真实读入内容。[Blender 打包说明](https://docs.blender.org/manual/en/4.5/files/blend/packed_data.html)和 [BAT v2 的版本限制](https://pypi.org/project/blender-asset-tracer/2.2.1/)供升级时对照。
- [USD 两个变体](usd2/summary.json)用 asset 类型属性隔离依赖查询。已用图层只返回两个，遍历全部依赖得到三个图层和两张图。隐藏未选中的绿图不影响红色，遍历可报告未解析。展开只留下已选状态，且本例把相对路径改成了制作机绝对路径。[换目录隔离](move2/result.json)证明源仍在时两个包都能解析，断开源后只有显式重写的相对路径有效。仅改已知同一文件，检查路径在包内、存在且哈希符合。[OpenUSD 依赖与路径接口](https://openusd.org/25.11/api/dependencies_8h.html)。
- 本机 [最初尝试](usd1.log)和 [复现](usd4.log)在中文目录失败。相同父目录试验的 asset、资产、资产副本成功，开源验证03 失败，进程直接启动和运行后切目录结果一致。说明不能笼统归因到所有中文。用隔离临时 ASCII 路径跑通，最终路径仍需复核。详见 [重复对照](move3/result.json)，未改系统区域设置。flat.usda 的绝对路径是有意保留的负例。
- [网页七个配色文件](var1/result.json)通过格式校验，错误数均为零，部分有未使用项提示。无配色、同名歧义和映射到原色共三件不能完成页面要求。普通样件本身可以合法用于固定色任务。显式选索引、按 primitive 查映射、获取最终材质、恢复原材质才算验证。required 变体触发 GLTFLoader 警告，手动适配仍可运行。参照 [Khronos 变体规范](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_variants/README.md)和 [Three.js 示例](https://github.com/mrdoob/three.js/blob/dev/examples/webgl_loader_gltf_variants.html)。这组没有做 USD 到 GLB 自动转换。

## 4 · 检查器也要有适用域

故意在写出 GLB 后中断，[4 个作业](exit1/result.json)生成相同字节。默认未捕获异常退出 0，用 [--python-exit-code 17](https://docs.blender.org/manual/it/4.5/advanced/command_line/arguments.html) 后退出 17，脚本自行捕获异常又是 0，正常完成为 0。只有最后一组写出后验检查标记。该标记只是演示，生产要绑定环境、输入、文件与真实观测。

本机直接运行 [ifBars 的 inspect_asset.py](https://github.com/ifBars/blender-agent-studio/blob/main/plugins/blender-agent-studio/skills/blender-asset-validation/scripts/inspect_asset.py)。原样代码与 MIT 声明在 .vendor，Git blob 为 63ce81fec89297a65301ea3d7d2652a15ddab8df。它能检查求值网格、空对象、坏数据和材质等。对 17 个动作、6 个贴图、7 个变体候选逐一新进程导入，结果为 [逐件记录](upstream1/rows.json)。

| 结构检查 | 网页任务通过 | 网页任务未过 |
|---|---:|---:|
| 完成且结构通过 | 10 | 15 |
| 导入器不支持压缩，未判定 | 4 | 1 |

这是刻意设计的破坏性对照集合，分母是文件条件，不能代表缺陷发生率或检查器准确率。保留结构检查，在压缩前运行。压缩后增加目标端解码和动作复核。不要为了让通用检查器通过就删掉业务所需扩展。

[回退实验](fallback4/summary.json)和[独立重跑](fallback5/summary.json)用同一 24 Hz 配置。-cc 和 -cf 同用会被 [本机 CLI 拒绝](fallback1/with.log)。最初浏览器只提供 GLB，出现 [404](fallback2/without.log)，据此补全外部缓冲区与截断负控。

| 文件 | 字节 | 有解码器 | 无解码器只发 GLB | 无解码器且包完整 | Blender 结构 |
|---|---:|---|---|---|---|
| 未启用 Meshopt 压缩 | 43596 | 通过 | 通过 | 通过 | 通过 |
| -cc | 21332 | 通过 | 失败 | 失败 | 无法导入 |
| -c | 22432 | 通过 | 失败 | 失败 | 无法导入 |
| -c -cf | 22436 加 39384 | 通过 | 失败 | 通过 | 通过 |

截断到 20 字节再次失败。61820 是回退包两文件存储总量，不代表每个客户端实际下载量，不含解码器。单一环境直接选能工作的最小组合。多个环境再比较单包、双包、缓存与降级。[工具参数](https://github.com/zeux/meshoptimizer/blob/master/gltf/README.md)。

## 5 · 只在有需求时加工具

- [dcc-mcp-blender](https://github.com/dcc-mcp/dcc-mcp-blender)用于必须常驻视窗的交互。借用实例识别和工具参数发现，保留单一写者。简单批量任务继续 CLI。[BlenderWorld](https://github.com/QwenLM/BlenderWorld)借用结构、画面分开看与独立渲染，不照搬权重。[镜头检查 Skill](https://github.com/aaddrick/scripting-blender-scenes)作为方法参考。只看过资料，未启动这些系统。
- [DVC](https://github.com/treeverse/dvc.org/blob/main/content/docs/user-guide/pipelines/defining-pipelines.md)适合确实有跨版本增量需求时。[Pyblish](https://pyblish.readthedocs.io/en/stable/)适合验证规则需要跨工具复用时。[Flamenco](https://flamenco.blender.org/usage/shared-storage/)需要先解决共享存储。小批次先留本地文件和日志。
- 自写的[本地 Skill](../skill/inspect-3d-handoff/SKILL.md)未安装到个人配置。[23 个脚本回放](gate1/results.json)是使用现成测量结果的后验核验，4 通过，8 不符，11 未知。独立 Agent 从原始候选复查后建议拆成逐帧要求，已增加[六项对照](frames1/results.json)。丢掉第四帧后单独返回未知。脚本不替代真实读回，也不提供证据防伪或发布权限。

## 复跑

本目录运行，输出目录名必须是未用过的同级新名。依赖前批的 blenderlab/out/source.blend、web 目录及其锁定依赖。LAB_BLENDER 可指向 Blender 4.5.5。Python 安装记录见 [usd-install.json](usd-install.json)，两源 wheel 摘要相同。使用相同环境时执行所需分支。

~~~powershell
python -B run.py trial_new
python -B exit_probe.py exit_new
python -B -m pip install --target .deps --no-deps --only-binary=:all: usd-core==26.11
python -B variants.py usd_new ascii
python -B relocate.py move_new
Push-Location ../../web
node ../开源验证03/handoff/webvariants.mjs var_new
Pop-Location
python -B upstream_compare.py upstream_new
python -B fallback.py fallback_new
python -B test_gate.py gate_new
python -B frames.py frames_new
~~~

run.py 运行新的完整母版试验，其他脚本有意固定已有 trial3、trial4、trial5、usd2 或 var1 为对照，详见各脚本。早期脚本快照在 trial2 与 trial3/scripts 中，应按原相对位置在隔离副本中使用。旧版本故障已保留。试验目录中的外链文件会恢复为红色，判断历史状态使用当次日志和成品，不能按恢复后的目录倒推。
