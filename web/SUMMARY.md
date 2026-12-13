# W 组与 B→W 复核记录

## 实测结论

**先保留部件、热点和属性，再按实测精度压缩。** 相同的模型在本机浏览器里可以成功载入、画面完全相同，热点却已经丢失或偏位。若页面支持局部换色，还要在最终 GLB 中点击一个实例，确认另一个实例保持原值。

| 试验 | 输入 | 结果 | 原始记录 |
|---|---|---|---|
| W 双柜 | 15 种处理配方，其中有字节相同的产物。21 条操作组合，含负控 | 15 份 glTF 校验报告都为零错误。20 条可加载，14 条画面单独换色通过，10 条语义通过，7 条两项都通过 | [逐项表](reports/browser.csv) · [完整值与环境](reports/browser.json) |
| 复测 | 第一轮同版文件在新进程 Chrome、Edge 各执行 21 条 | 42 条与初轮功能字段一致。40 条有截图，PNG 哈希一致。另两条都如预期因未接入解码器而无法加载 | [重复表](reports/repeat.csv) · [哈希分组](reports/repeat.json) |
| B→W | Blender 八种导出配置，Three.js 独立射线与实体回读 | 8 份零错误、零警告且可加载，只有 applied 同时保留中孔、三槽、两点、热点和属性 | [逐项表](reports/blender.csv) · [完整命中点](reports/blender.json) |
| B→优化→W | 18 条，含上一组的 3 份控制样本，部分配方生成相同字节 | 以原组 0.01 毫米检查精度，5 条通过。为观察门槛敏感性另算 1 毫米情景，10 条通过 | [逐项表](reports/post.csv) · [解析、点位、坐标](reports/post.json) |

所有试验含有故意失败对照。各轮共享样本，不能累加成独立样本数，也不能当作业务良率。独立指网页端按实际模型重新读取，不读取 Blender 给出的成功标志。

## 一、双柜样件

[样件代码](build.mjs)使用 Three 圆角体和 glTF-Transform 创建 A、B 两个柜子。外壳、面板与拉手各复用一份几何和材质。两个门节点各有独立 partId，空热点节点各有独立 hotspotId。与其余部件完全相同的 offset 负控仅把 A 热点右移 0.32 个坐标单位。

[网页](runtime.mjs)固定 720 × 480 正交机位。Playwright 在 A 门几何中心投影处执行一次真实鼠标点击。应用根据射线命中更改颜色，另行核对以下要求。

- 画面检查通过条件为 WebGL 原生 readPixels 读取两门中心，A 至少一个通道变化超过 30/255，B 所有通道变化都不超过 2/255。本试验只验证换色隔离，不验证准确品牌色。
- 语义检查须从两处射线命中对象或其父级分别找到 door-A 和 door-B，实际点击命中 door-A，且每个热点 ID 唯一，世界位置与预设值误差小于 0.001。名称存在另行记录。点击坐标来自已知相机和门中心，故能揭示可点选但外部热点不可用的情况。
- 文件校验、业务属性、显示结果分别记录。Khronos 校验器在压缩或 GPU 实例扩展上出现 UNSUPPORTED_EXTENSION 提示，零错误无法证明扩展已被完整验证。详见 [压缩文件校验](reports/compressed.json)。

| 操作或配置 | 本次观察 | 使用边界 |
|---|---|---|
| 直接改共享材质 | 两门中心都从 RGB 68,200,193 变为 242,79,59 | [串改截图](screens/source_shared.png) |
| 只克隆命中对象的材质再改 | 独立对象 A 改色，B 保持原值 | [正确截图](screens/source_clone.png)，只在材质确实从属于被改对象时有效 |
| 默认 prune | 空热点丢失，门仍能被点击并单独换色 | [截图](screens/prune_clone.png) 与正确版本、[热点偏位版](screens/offset_clone.png)逐字节相同，SHA-256 为 6d9cc4115089cd4ff40133b779692abc359a53923ddc8b149113a6ca48f78260 |
| prune 保留叶节点或保留自定义属性 | 本组都通过 | keepExtras 依赖热点确有自定义属性，若空节点没有属性须另行复核 |
| gltfpack 默认 | 38,440 字节，缺少业务 ID 和空热点 | 只加 -kn 恢复了名称，但无 ID。只加 -ke 能保住门的 ID，却仍丢空热点 |
| -kn -ke -km | 38,724 字节，同时保留热点和部件 ID | 比默认多 284 字节。若上游已删掉热点，再加这些选项也无法找回 |
| 保护选项再加 -cc | 15,668 字节，启用 MeshoptDecoder 时通过 | 同文件不为 GLTFLoader 设置解码器时加载失败，错误文本见逐项表 |
| -mi -ke | 6 次绘制变 3 次，实例合并后材质 clone 仍串改。按 instanceId 使用 setColorAt 可隔离颜色，但未找回业务 ID 和热点 | 使用实例化时需另设可验证的业务映射。加入 -kn 后 gltfpack 日志明确提示实例化被禁用，实测回到 6 次绘制 |
| -mm | 6 次绘制变 3 次，直接改材质影响另一个门 | 静态合并应排除需要独立变更的业务对象 |

## 二、Blender 导出后复核

[跨组代码](inspect.mjs)只使用 export_jobs.json 的文件名和导出配置，运行时在可见节点中读取 Sole、TwinDot_L、TwinDot_R、Hotspot 和 sole-A 属性。对 Sole 从 (x,y,2) 沿负 Z 方向投射，范围 4。用 x=-0.69、y=0 证实边界 Z≈0.11，中心无命中判定中孔，x=0.34、y 分别为 -0.18、0、0.18 的三个命中 Z≈0.07 表示局部凹槽。检查精度 0.00001。有限射线只反映这些位置，全表面精度仍待专门检验。

- 关闭应用修改器时，四组均无孔无槽。
- 仅导出选中对象时，四组均缺两点和热点。
- 关闭额外属性时，四组均缺 part_id。
- [applied 正面](screens/blender/applied.png)的三个槽难以凭肉眼辨认。[同版斜视](screens/oblique/applied.png)变化仍很弱。[启用侧光和投影](screens/oblique/applied_shadow.png)能清楚看到三槽。对照 [未应用修改器](screens/oblique/full_shadow.png)。只切换镜头与诊断灯光，没有修改几何。

## 三、同样件的二次优化

[追加测试](post.mjs)在应用修改器且导出全部对象和属性的 applied.glb 上，更改 gltfpack 参数或先运行 prune。除射线外，检查三件业务对象的名称与 part_id 是否唯一对应，能否解析到唯一可见网格，Hotspot 名称、kind 和位置是否正确。在孔内 x=0、0.04、0.08 验证穿过，孔外 x=0.12、0.15 验证有实体。以下最大偏差仅指边界和三槽四个探点的绝对 Z 值。按 1 个坐标单位为 1 米换算。

| 方案 | 文件字节 | 最大偏差，毫米 | 判断 |
|---|---:|---:|---|
| 母版导出 | 94,704 | 约 0.000007 | 严格通过 |
| 保护名称、属性、材质，8 位位置 | 41,952 | 1.961 | 两个精度情景均失败 |
| 同上，10 / 12 / 14 位 | 41,960 / 41,980 / 41,984 | 0.528 / 0.122 / 0.033 | 只在 1 毫米情景通过 |
| 同上，默认 14 位再压缩 | 17,932 | 0.033 | 保留辨识特征，严格精度未达标 |
| 同上，16 位再压缩 | 19,620 | 0.00764 | 严格通过 |
| 关闭量化再压缩 | 42,984 | 约 0.000007 | 严格通过 |

量化后，Sole 可能成为有明确身份的父节点，真正的网格位于其子节点。如果仅根据名称直接断言对象是 Mesh，会把结构重排误判成几何丢失。反过来，无身份映射的模型即使可见也不能认领为目标对象。表中 measured=false 时，局部孔与偏差标空，不把未测当作实际堵孔。不能由一个样件推导统一位数或绝对容差。此组扩充了对照条件，避免为了通过而事后放宽原验收标准。

## 四、环境、命令与原始记录

复核时发现[初版比较器](logs/repeat-01.mjs)把两端都没有截图的情况算成相同。保留[原始表](logs/repeat-01.csv)后修正代码，两种浏览器重新执行。[复测日志](logs/repeat-02.log)显示功能差异 0，有效截图差异 0，不可比 2。当前表中的不可比用空单元格表示，JSON 用 null。logs/code-sha256.csv 为修订前快照。

Windows x64，Node 24.21.0，npm 11.19.0。Three 0.187.0，glTF-Transform 4.5.1，gltfpack 和 meshoptimizer 1.3.0，glTF-Validator 2.0.0-dev.3.10，Playwright Core 1.66.0。Chrome 159.0.8154.58 和 Edge 158.0.4370.61 均为 Chromium 内核，使用 ANGLE SwiftShader 软件 WebGL2。跨进程或这两个浏览器的复测不等于覆盖不同 GPU、手机、Safari 或独立渲染内核。截图 readPixels 会触发驱动等待，因此本组不给出帧率、启动耗时或性能收益结论。文件大小为原始字节数，gzip 另列。

本机在 web 下隔离安装 npm 包，初始 npm init -y 后用 npm install --save-exact --no-fund --no-audit three playwright-core @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions gltf-validator meshoptimizer gltfpack。实际版本由 [锁文件](package-lock.json) 固定。[浏览器驱动](browser.mjs)临时绑定回环地址随机端口，页面只接收本地内容。可通过 CHROME_PATH 和 EDGE_PATH 选择本机浏览器。

从 web 目录在 PowerShell 复跑，先完成上一层 blenderlab 原始导出再运行跨组步骤。下列操作会重建同名输出，保留本批原始结果可先复制整个实验目录后再运行。

```powershell
npm.cmd ci --no-fund --no-audit
node run.mjs
node repeat.mjs
node inspect.mjs
node oblique.mjs
node post.mjs
```

只复跑双柜组用前 3 行即可。使用 node inspect.mjs 跟随自有 GLB 路径时结果另写入 reports/custom 及 screens/custom，通用输出仅供查阅，五项特定检查仅适用上述坐标和命名约定。

- [安装记录](logs/install.log)、[环境](logs/dependencies.log)、[试加载](logs/browser-smoke.log)、[生成工具首次日志](logs/build-first.log)。
- [21 条原始日志](logs/run-01.log)、[两个新进程复测](logs/repeat-01.log)、[八组跨工具日志](logs/inspect-01.log)，每条原始报告含 GLB SHA-256 和浏览器实际读数。
- [首轮优化记录](logs/post-01.json)共 16 条，最初将无法解析对象的 localOpen 记为 false，已修正为 null 并增加两条严格精度对照，见[最终轮日志](logs/post-02.log)。默认与只开 -ke 两组均缺身份映射，不能解释为孔被封闭。
- [首次斜视](logs/shadow_bias_0001.png)出现自阴影细纹。将阴影偏移值从 -0.0001 调为 -0.00045 后复核，[最终日志](logs/oblique-02.log)及[相机、灯光、样件指纹](reports/oblique_applied.json)留档。没有覆盖第一组正面截图。
