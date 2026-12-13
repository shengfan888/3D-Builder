# 透明罩内的镂空卡，改哪一层才有效

**如果内卡的透明度只表示镂空，保留外罩透射和深度设置，将内卡从 BLEND 改为 MASK。** 本例阈值 0.5。两处机位的环上四点全部恢复，中心孔和环外两点仍然留空，四点与同罩实色参照的最大通道差为 0。若内件本身需要半透明，这种改法会破坏内容。

| BLEND，内卡消失 | 关闭罩的深度写入，内卡颜色异常 | 只改内卡为 MASK |
|---|---|---|
| ![透射罩内环形卡消失](views/blend-glass-0.png) | ![环重现但没有经过罩的着色](views/blend-noDepth-0.png) | ![镂空和罩色均恢复](views/mask-glass-0.png) |

[4 条诊断策略](findings.csv) · [完整读数、环境和 GLB 指纹](results.json) · [造件与测量](scene.mjs) · [网页驱动与断言](run.mjs) · [修复件](samples/mask.glb) · [斜视结果](views/mask-glass-28.png)

## 如何区分内件消失、错误叠加和正确透射

在浏览器用 [GLTFExporter](https://threejs.org/docs/pages/GLTFExporter.html) 导出 5 个 GLB，写入本地后逐个重新送给 [GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html)。蓝色薄球罩的 transmission 为 1，IOR 为 1.45，厚度参数 0，粗糙度 0.06。罩内是带橙色环形贴图的平面，背后为蓝色墙。以世界坐标指定环上四点、环心和环外各一点。透视相机水平角 0° 和 28°，相机高度 0.15。每个机位做 9 组条件，共 18 条。每条先隐藏内卡，再显示，读回相同位置的 WebGL 像素。

| 条件 | 环上可辨点 | 正确留空点 | 第一处环点 RGB | 与罩内实心参照最大通道差 |
|---|---:|---:|---|---:|
| [移走罩，二值卡 BLEND](views/blend-naked-0.png) | 4/4 | 2/2 | 247,84,40 | 仅作无罩对照 |
| [实心卡，保留罩](views/solid-glass-0.png) | 4/4 | 0/2 | 138,71,39 | 0 |
| [二值卡 BLEND](views/blend-glass-0.png) | 0/4 | 2/2 | 8,42,84 | 130 |
| [同卡 renderOrder 设为 −1000](views/blend-order-0.png) | 0/4 | 2/2 | 8,42,84 | 130 |
| [关罩写深度](views/blend-noDepth-0.png) | 4/4 | 2/2 | 247,84,40 | 109 |
| [二值卡 MASK](views/mask-glass-0.png) | 4/4 | 2/2 | 138,71,39 | 0 |
| [MASK，临时把罩设为不透明](views/mask-opaqueCover-0.png) | 0/4 | 2/2 | 17,21,26 | 仅作遮挡对照 |
| [移走罩，半透明卡 BLEND](views/partial-naked-0.png) | 4/4 | 2/2 | 108,64,68 | 单独检查半透明 |
| [移走罩，同一半透明卡改 MASK](views/cut-naked-0.png) | 0/4 | 2/2 | 24,51,85 | 单独检查半透明 |

表内 RGB 取正面，两个角度的点数判定一致。以显示内卡前后 RGB 最大通道差超过 40/255 判断环上可辨，以不超过 2/255 判断留空。罩色检查要求环上四点各通道与实心参照相差不超过 3/255。实心内卡在环上有正确罩色，却会填掉镂空。关闭罩写深度可通过点数检查，却保留了无罩颜色。只有把三项一起检查，才可识别这两种错误。原始结果里统一计算的 tintError 只对同一透射罩下的二值环形卡有验收意义。

## 为什么调整顺序无效

Three.js r187 的 [WebGLRenderLists](https://github.com/mrdoob/three.js/blob/r187/src/renderers/webgl/WebGLRenderLists.js) 分开管理不透明、透射和透明对象，各自排序。[WebGLRenderer](https://github.com/mrdoob/three.js/blob/r187/src/renderers/WebGLRenderer.js) 的透射预处理会绘制不透明列表。本例的 BLEND 卡留在透明列表里，随后遇到罩的深度遮挡。在同一列表内提前排序不能把内卡放入这次透射采样。二值卡改用 MASK 后，环上像素能参与该采样，透明孔按阈值丢弃。

**边界**　同样的阈值会删除 Alpha 为 96/255 的半透明环，即使移走罩也会失败。连续透明度、毛发边缘、多层透明物体、实心玻璃厚度、折射位移和移动 GPU 均未完成验收。同罩实心卡提供的是相对参照，没有标定真实玻璃。该实验只说明指定渲染器的一个故障机制，不能据此推断历史手办的实际故障。参考 [KHR_materials_transmission](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_transmission/README.md) 和 [Three.js 材质属性](https://threejs.org/docs/pages/Material.html)。

## 复跑

在副本的 shell 目录执行，安装和版本沿用相邻 [runtime 锁文件](../runtime/package-lock.json)。Three.js [r187](https://github.com/mrdoob/three.js/releases/tag/r187) 采用 [MIT](https://github.com/mrdoob/three.js/blob/r187/LICENSE)，[Playwright Core 1.66.0](https://github.com/microsoft/playwright/releases/tag/v1.66.0) 采用 [Apache-2.0](https://github.com/microsoft/playwright)。Node 24.21.0，Chrome 159.0.8154.58，软件 WebGL2，400 × 400。可用 CHROME_PATH 指定本机浏览器。依赖已安装时只需第二行。驱动只读取本机白名单内容，重建同名样件、截图与读数。

~~~powershell
npm.cmd ci --prefix ../runtime --ignore-scripts --no-fund --no-audit
node run.mjs
~~~
