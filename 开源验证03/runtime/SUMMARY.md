# 网站实例合批后，点击、热点与指定色能否一起保住

**双柜上可以。** 继续发布前批 15,668 B 的受保护压缩件，读取业务层级后，在 Three.js 中按相同几何和材质合批。单次渲染从 6 次绘制变成 3 次。A、B 实例倒序后，真实鼠标依次点 A、点 B、再点 A 复原，三步均能认领业务对象、独立变色并恢复指定颜色。无须从已删除身份的实例化文件猜回门号。此结论只涉及双柜、刚性批次和纯色诊断，帧率、内存与移动硬件仍未测。

[15 条策略](findings.csv) · [主轮读数](results.json) · [三轮复核](sweep.json) · [驱动与断言](run.mjs) · [运行时合批](runtime.mjs) · [跨引擎探针](cross.mjs) · [合成试件](fixtures.mjs)

## 先按交付条件选路

| 条件 | 建议做法 | 本次证据 |
|---|---|---|
| 只需两个部件独立改色 | 保留独立对象、隔离材质，在最终页面验证 | 压缩包直接载入 6 次绘制，全部检查通过 |
| 静态重复件较多，有合批需求 | 先验证层级和局部热点，再同时生成实例矩阵与批次内业务表 | 同一压缩包合批 3 次绘制，颠倒实例顺序仍通过 |
| 必须交付已合批的 GLB | 导出时同步写入实例键与映射表，按目标加载器选择读取路径 | Three.js 可读自定义键。Babylon.js 本版能取槽位，需同版业务表配合 |
| 主包解码器缺失 | 识别本次已知 Meshopt 错误后，加载另存的 38,724 B 保护件，重新执行同一套检查 | 实际关闭解码器后恢复。前批无图层身份、丢热点、热点偏移三件各自被拒绝 |

这里的绘制数来自 WebGLRenderer.info.render.calls。画面采用无光照诊断材质，模型无纹理、动画、蒙皮或材质数组。合批是否在真机更快仍要逐场景测量。跨引擎用的 GLB 是新构造的无压缩试件，每件 212,916 B，与 15,668 B 主包属于不同实验。

## 哪些对照改变了程序

| 检验 | 故意留下的错误 | 修复和读数 |
|---|---|---|
| 身份与可见换色 | 倒序后仍按固定序号找门。点击 A 返回 door-B，但三步画面全对 | 创建实例的同时按批次对象和槽位登记 partId。A 对应槽 1，B 对应槽 0 |
| 目标色与独立性 | 在原底色上设置实例红色，邻门稳定，A 读到 RGB(59,63,43) | 使用白色无光照底材，把原线性底色放进各自实例。读取 A 为 (242,79,59)，B 为 (63,209,197)。随后 B 变成 (67,122,255)，复原 A 时 B 保持该值 |
| 热点与父级变换 | 冻结初始世界坐标。父级绕 Y 转 0.39 弧度、统一缩放 0.87 并平移后，A、B 热点分别偏离 78.82 和 31.42 CSS 像素 | 先求热点在真实网格的局部坐标，再经实例矩阵和批次世界矩阵变换。两点投影误差各低于 0.00001 CSS 像素 |
| 热点与可见网格 | 先渲染，再把所有实例局部 X 加 12，批次祖先 X 减 12。世界坐标保持，旧包围球使绘制降为 0，点击都未命中 | 提交实例矩阵并重新计算包围球，恢复 3 次绘制、可点且颜色正确 |

预期位置从已知双柜设计坐标独立计算。A、B 热点分别为 (−1.1,0,0.46) 和 (1.1,0,0.46)。鼠标使用设计点投影，在画布上点击，业务热点位置另查。点击成功不能掩盖热点数据偏移。读数来自 WebGL2 的 readPixels，诊断色每通道容差 2/255，单次变化须至少一个通道超过 30/255，热点误差须小于 0.001 坐标单位。没有实测 DOM 热点按钮或带光照的品牌色还原。

## 跨引擎如何防止认错对象

从前批 source.glb 复制几何与材质，按现有门号在生成实例时写入自定义浮点标量 _ID。使用 101、202 两个可精确表示的小整数。另制槽位反序和键重复的样本。只支持该样件的单缓冲、纯平移层级和一个可改色批次。跨引擎部分用同一世界坐标的两条射线检查拾取，不含第二引擎的换色和外观验收。

| GLB | 两个引擎都得到的 A/B 槽位 | Three.js r187 | Babylon.js 9.39.0 | 加入受检的映射表 |
|---|---|---|---|---|
| [正序](samples/ab.glb) | 0 / 1 | 101 / 202 | 无 _ID 属性 | 两端都能还原 A / B |
| [倒序](samples/ba.glb) | 1 / 0 | 101 / 202 | 无 _ID 属性 | 两端都能还原 A / B |
| [重复键](samples/dup.glb) | 0 / 1 | 101 / 101 | 无 _ID 属性 | 两端都拒绝 |

[扩展规范](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Vendor/EXT_mesh_gpu_instancing/README.md)允许项目自定义实例属性。[Three.js 加载器](https://github.com/mrdoob/three.js/blob/r187/examples/jsm/loaders/GLTFLoader.js)保留该属性，[Babylon.js 9.39.0 加载器](https://github.com/BabylonJS/Babylon.js/blob/9.39.0/packages/dev/loaders/src/glTF/2.0/Extensions/EXT_mesh_gpu_instancing.pure.ts)处理平移、旋转、缩放和 _COLOR_0。启用[薄实例拾取](https://doc.babylonjs.com/features/featuresDeepDive/mesh/copies/thinInstances)后能获得槽位。本试件以唯一批次名 group_1 加槽位查询，若项目中名称冲突或加载器改名，应改用受控批次键并复核。

错版本表能被 GLB 摘要发现。再把正确表内的两个键调换，保留 GLB 摘要，Babylon.js 按表返回 B / A。Three.js 可用内嵌键发现矛盾。加入[双文件清单](samples/release.json)，用 [Web Crypto 的摘要接口](https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/digest)核对两份文件，二者都拒绝错序表。若错误内容在生成清单前就已存在，摘要仍可能通过。还须做唯一性、数量、覆盖范围、已知位置和真实操作检查。该试验假定发布清单可信，不涉及签名和来源认证。

## 分轮与收敛依据

轮次是问题分组。每次运行驱动会一起执行各组检查。下列对照共用同一几何，不计作独立资产或通过率。

| 轮 | 方向 | 新发现或停止理由 |
|---|---|---|
| 1 | 层级、解码与保护件 | 缺解码器能回退。缺身份、缺点、点错位须分开拦截 |
| 2 | 合批与倒序 | 视觉正确时仍可能写错业务对象 |
| 3 | 精确色与可逆操作 | 只验邻件不变会放过底色相乘 |
| 4 | 父级变换 | 需要局部锚点随批次变换 |
| 5 | 同一 GLB 跨加载器 | 自定义键的读取能力不同 |
| 6 | 版本混用与错表 | GLB 和表要同时绑定，仍要检查重复键 |
| 7 | 动态修改与上游替代 | 批次边界需失效更新。另查离线自动实例化与异几何批处理 |
| 8 | [替换为不含 Meshopt 的保护包](results-pack.json) | 13 条网页和 6 条射线结果向量无变化 |
| 9 | [390 宽视口、DPR 1、画布缩为 46%](results-scaled.json) | 同一组 19 条结果向量无变化 |
| 10 | [换 Edge 新进程](results-edge.json) | 同一组 19 条结果向量无变化 |

比较项包含拒绝原因、绘制次数、身份、热点、隔离、精确色、操作槽位、两端键值可用性、错版及错表处理。新增高价值结果须改变发布选择、暴露未被检出的错误，或提出能通过正负控的新修复。后三组没有增加这种结果，本组停止组合。复测未要求逐像素一致。Chrome 和 Edge 都是 Chromium，软件渲染都用 ANGLE SwiftShader，不能外推到手机、Safari 或独立 GPU。

## 哪些开源代码适合改

- 目前保留默认加载器。利用 [Three.js 的实例 API](https://threejs.org/docs/pages/InstancedMesh.html)和[拾取 API](https://threejs.org/docs/pages/Raycaster.html)维护项目的业务映射。实例色参与[顶点颜色乘法](https://github.com/mrdoob/three.js/blob/r187/src/renderers/shaders/ShaderChunk/color_vertex.glsl.js)，再与[片元底色相乘](https://github.com/mrdoob/three.js/blob/r187/src/renderers/shaders/ShaderChunk/color_fragment.glsl.js)。指定颜色要标明[输入与工作色域](https://threejs.org/docs/pages/Color.html)。
- 若要离线生成海量静态件，可在 [glTF Transform 的 instance 收集节点阶段](https://github.com/donmccurdy/glTF-Transform/blob/main/packages/functions/src/instance.ts)同步产出映射，并核对跳过动画的逻辑。异几何共享材质再考虑 [BatchedMesh](https://threejs.org/docs/pages/BatchedMesh.html)。固定商品配色可查 [KHR_materials_variants](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_variants/README.md)，仍需另建独立部件状态。这三条只查源码或文档。
- 版本与许可按[锁文件](package-lock.json)固定。使用 [Three r187](https://github.com/mrdoob/three.js/releases/tag/r187)（[MIT](https://github.com/mrdoob/three.js/blob/r187/LICENSE)）、[meshoptimizer 1.3.0](https://github.com/zeux/meshoptimizer/releases/tag/v1.3)（[MIT](https://github.com/zeux/meshoptimizer)）、[Babylon.js 与加载器 9.39.0](https://github.com/BabylonJS/Babylon.js/releases/tag/9.39.0)（[Apache-2.0](https://github.com/BabylonJS/Babylon.js/blob/9.39.0/license.md)）和 [Playwright Core 1.66.0](https://github.com/microsoft/playwright/releases/tag/v1.66.0)（[Apache-2.0](https://github.com/microsoft/playwright)）。[gltfpack 解码说明](https://meshoptimizer.org/gltf/)解释主包依赖。仅查阅的 [glTF Transform](https://github.com/donmccurdy/glTF-Transform) 在前批本机安装版为 4.5.1，许可 MIT。

## 复跑

在本目录的副本中执行。Node 24.21.0，Chrome 159.0.8154.58，Edge 158.0.4370.61。默认查找 Windows 常见安装路径，可设 CHROME_PATH 与 EDGE_PATH。安装时从 npm 获取依赖。页面在 Playwright 路由内仅返回白名单里的本地字节，其余请求中止。主轮记录所有样件哈希，运行会重建同名结果和三份自造试件。只跑 Chrome 主轮用 node run.mjs。

~~~powershell
npm.cmd ci --ignore-scripts --no-fund --no-audit
node sweep.mjs
~~~
