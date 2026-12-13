# 拾取、打包与受光的四项反查

## 实跑

**X01　透明孔能否点穿（H03、W06）。** 直接读取[二值环形卡](../shell/samples/mask.glb)，只将卡片和背板列为候选。沿负 Z 轴发出六条射线。Three.js r187 的 [Mesh.raycast](https://github.com/mrdoob/three.js/blob/r187/src/objects/Mesh.js#L402-L473) 对六点都先命中卡片，孔心和环外判错。按命中 UV 采样 PNG，低于 0.5 则继续查下一命中。四处环面仍选卡片，两处留空选中背板。只在业务允许点穿时启用。本例用最近像素且避开边缘，未覆盖半透明、多级缩图或折射。

**X02　最后一次打包会丢实例键（W08、W10）。** [正序](../runtime/samples/ab.glb)和[倒序](../runtime/samples/ba.glb)均已实例化，左右门的槽位互换，但打包前左右读数始终为 101、202。用 gltfpack 1.3.0 重写后，四次退出码均为 0。标准输出均警告忽略实例属性 `_ID`，标准错误为空。[实例解析代码](https://github.com/zeux/meshoptimizer/blob/v1.3/gltf/parsegltf.cpp#L288-L309)与[顶点字段支持范围](https://github.com/zeux/meshoptimizer/blob/v1.3/gltf/README.md#L91-L95)有区别。

| 打包选项 | 两件各自字节数 | 左右射线命中 Paint | 命中携带实例键 |
|---|---:|---:|---:|
| 原件 | 212916 | 4/4 | 4/4 |
| `-kn -km -ke -kv` | 38772 | 4/4 | 0/4 |
| 同上加 `-cc` | 16172 | 4/4 | 0/4 |

四件输出的实例节点都缺名称，拾取对象从 `group_1` 变成 `mesh_1`。不能直接沿用原批次名查表。优先保留原层级在网页合批。必须离线合批时，最终优化后按可追溯关系写入业务键和配套表，再核验正倒序命中。若已失去对应关系，退回有身份的版本。本次未实现补键器。

## 仅核对源码

**X03　有厚度的缩放实例（W03、W13）。** [glTF Transform](https://github.com/donmccurdy/glTF-Transform/blob/main/packages/functions/src/instance.ts#L73-L75) 对带体积材质且有[非单位世界缩放](https://github.com/donmccurdy/glTF-Transform/blob/main/packages/functions/src/instance.ts#L156-L164)的组跳过实例化。Three.js r187 [顶点位置](https://github.com/mrdoob/three.js/blob/r187/src/renderers/shaders/ShaderChunk/worldpos_vertex.glsl.js#L13-L17)考虑实例矩阵，[透射光程](https://github.com/mrdoob/three.js/blob/r187/src/renderers/shaders/ShaderChunk/transmission_pars_fragment.glsl.js#L114-L125)取[批次模型矩阵](https://github.com/mrdoob/three.js/blob/r187/src/renderers/WebGLRenderer.js#L2671)。先保留独立网格，另用一倍、两倍染色厚件比较合批前后的透射色。H03 的零厚度罩无法检出此风险。

**X04　画幅与灯距（M14、W05）。** [灯光规范](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md#light-properties)规定缩放不自动更改强度和范围。按 [Three.js 的衰减函数](https://github.com/mrdoob/three.js/blob/r187/src/renderers/shaders/ShaderChunk/lights_pars_begin.glsl.js#L56-L63)及[点光源默认指数 2](https://github.com/mrdoob/three.js/blob/r187/src/lights/PointLight.js#L24-L26)，无限范围且避开近距钳位时，灯距加倍会使该灯直射照度降至四分之一。适配画幅优先移动相机。拟固定曝光对照方向光、点光源与无光照色块，查线性值。

## 复跑

在本目录执行 `node run.mjs`。使用 Node 24.21.0、Python 的 Pillow 13.0.0 解码内嵌 PNG，复用 `../runtime/node_modules` 的 Three.js 0.187.0 和 meshoptimizer 1.3.0，以及 `../../web/node_modules/gltfpack`。仅在 Node 中加载和拾取。输出四份 GLB 和[原始读数、哈希及命令参数](results.json)。[脚本](run.mjs) · [记录表](findings.csv)
