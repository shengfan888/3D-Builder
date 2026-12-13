# 母版、修复和贴图的选择

**先保住会被下游操作抹掉的控制信息。** 静态布尔板可以按上批方案在发布时应用修改器。带表情键的曲面要另走一条导出路径。局部改形时先圈定不允许动的地标，补洞时先知道哪个开口必须留着。UV 底色、切线以及缩小时的边缘应分开验收。现成库负责数值求解和读写，团队只需维护部件规则、少量转换和下述反例。

[16 项策略与规则对应](findings.csv)中 11 项为本机实跑，涉及重复使用同一试件的多个判断。主实验共有 13 个 GLB、6 张 CSV、147 行数据。独立进程再跑一次，[19 份文件逐字节一致](repeat.json)。所有试件均由脚本生成，未读取或上传用户照片。没有验证真实人物还原、完整骨骼动画、设备着色或量产良率。

## 第 1 轮 · 如何保留局部造型和表情控制

从[上批静态板](../../blenderlab/SUMMARY.md)的参数出发，查 [Blender glTF 导出说明](https://docs.blender.org/manual/en/4.5/addons/import_export/scene_gltf2.html)、[导出器参数源码](https://github.com/KhronosGroup/glTF-Blender-IO/blob/main/addons/io_scene_gltf2/__init__.py)和 [libigl ARAP 接口](https://github.com/libigl/libigl/blob/main/include/igl/arap.h)。实际用 [Blender 4.5 LTS](https://www.blender.org/releases/4-5/) 的本机 4.5.5 与内置 glTF I/O 4.5.49，版本见[日志](blender.log)。Blender 采用 [GPL](https://www.blender.org/about/license/)，导出器仓库为 [Apache-2.0](https://github.com/KhronosGroup/glTF-Blender-IO/blob/main/LICENSE.txt)。[libigl Python 绑定](https://github.com/libigl/libigl-python-bindings/releases) 2.6.3 用到核心模块，分发时须逐模块核对 [MPL-2.0 和可选部分许可](https://github.com/libigl/libigl)。

用 [morph.py](morph.py) 生成一块 80 × 60 mm 的弯曲控制网，63 个点，两个不对称的局部变形模拟一侧眼睑与嘴角。取二级细分后的形状作为对应权重的基准。每次读取实际 GLB 的目标数和名称，在 Blender 空场景重新导入、设置权重。逐向求两组顶点的最大最近点距离，再取两方向较大值。试件门槛为 825 点、两个指定键、距离不超过 0.01 mm。距离比较的是顶点集合，不能直接代表曲面距离、拓扑或法线一致性。

| [权重试验](out/morph.csv) | 顶点 / 键 | 通过 | 有效判断 |
|---|---|---|---|
| 关闭应用修改器 | 63 / 2 | 0/7 | 动态控制还在，细分结果没导出 |
| 打开应用修改器 | 825 / 0 | 0/7 | 静态基形位置正确，两个动态控制消失 |
| 重建细分后的键 | 825 / 2 | 7/7 | 最大距离 0.00000747 mm |
| 重建前再加 Y 轴 1.4 rad 扭转 | 825 / 2 | 3/7 | 基形及两个单键端点过，四个中间或混合状态全错，最大 0.08206 mm |

只在副本求基形和单键端点，核对面索引、点序对应与数量再重建形态键。非线性堆栈还得查两组半权重及两组双键。若失败，按用途只交付已验收姿态或回到母版修正形变。这里的转换脚本专为无贴图的曲面写成，不能直接迁移生产模型的 UV、权重、法线、驱动或材质。

同轮另用 [geometry_checks.py](geometry_checks.py) 在 475 点、864 面的弯曲网格上比较三种局部编辑。1 倍目标位移为 (1.2, 1.8, 4) mm。单点直改时边长变化 P95 为 0%，最严重一条却变化 141.31%，有一面法向与原面点积非正。只锁外圈的 ARAP 令邻近九个保护点最多漂移 2.3103 mm。再锁这九点，漂移归零，最大边长变化从 31.01% 升至 35.27%。三种方案均命中目标点。[九组数据](out/arap.csv)说明应同时约束目标、保护区和局部拉伸。法向转过直角也会触发这一报警，仍要查自交与真实轮廓。

## 第 2 轮 · 同样的几何为什么会读错颜色

查 [xatlas](https://github.com/jpcy/xatlas)、[Python 绑定的 vmapping 示例](https://github.com/mworchel/xatlas-python)和 [0.0.11 发行包](https://pypi.org/project/xatlas/0.0.11/)，两库均为 MIT。以 60 × 40 × 30 mm 长方体的六个纯色面为独立真值。固定每米 800 纹素，检查新索引反查源顶点后逐面一致。通过 Trimesh 写 GLB，再用独立读取器解析位置、UV、面和内嵌 PNG。8 件的 12 个三角面角点均在 1e-8 m 内，贴图逐像素与写入前相同。[代码](atlas.py)仅支持这里的矩形 UV 岛和无压缩、连续内存的测试文件。

先把 sRGB 颜色转线性值。每层用 2 × 2 均值缩小，奇数边重复末行或末列，双线性采样并钳制图像边界。任一通道绝对差超过 0.05 记错。每个三角形取 4 个内部点，另在每条外侧边向内取重心权重 0.01 的点，共 24 个，排除面内对角线。只在同一留白参数下作单因素比较。不同留白会影响打包位置和图集分辨率。

| [同一份 107 × 115 图集布局](out/atlas.csv) | 原层面内错误 | 第 2 层边缘错误 | 第 3 层边缘错误 |
|---|---|---|---|
| 按位置合成 8 点，留 4 像素并扩色 4 像素 | 36/48 | 17/24 | 20/24 |
| 按接缝保留 24 点，仅留 4 像素空白 | 0/48 | 18/24 | 18/24 |
| 按接缝保留 24 点，向外扩色 4 像素 | 0/48 | 0/24 | 10/24 |

先保留拆点映射，再向留白扩色，最后按使用尺寸选择阈值。留 8 并扩 8 的布局，第 3 层仍有 2/24 错。此处只模拟 CPU 采样，设备纹理过滤、压缩和各向异性尚未验证。六色面不能验证岛内图案朝向，实际重排既有贴图必须重投影或重烘。[首轮探索](explore/atlas.csv)只设目标分辨率并把对角线也计入边缘，实际生成 19 × 19 至 58 × 32 的小图，故改为固定密度并移除对角线。可用 `python -B -S atlas.py 新目录 --explore` 复查。

## 第 3 轮 · 布尔来源、补洞与尺寸变体

查 [Manifold 的来源记录实现](https://github.com/elalish/manifold/blob/master/src/manifold.cpp)、[4.0.0 包](https://pypi.org/project/manifold3d/4.0.0/)和 [Apache-2.0 许可](https://github.com/elalish/manifold/blob/master/LICENSE)。给板与切割体分配不同来源。按 `run_index / 3` 切分输出三角形，并用独立半径条件辨认孔壁。切孔后 32 个孔壁三角面均能追到切割体，执行 `as_original()` 后均无法对应。两件都是 80 面、7117.34037861 mm³。[三条记录](out/boolean.csv)中的简化对照没有减面。生产时在更换来源之前就把运行内编号映射到稳定工序 ID，网格重排后同步更新。

查 [Trimesh 修补代码](https://github.com/mikedh/trimesh/blob/main/trimesh/repair.py)和 [MIT 许可](https://github.com/mikedh/trimesh/blob/main/LICENSE.md)。在单层板上移除两个等大的方格，左边应保持开口，右边是缺面。用 libigl 的 `boundary_loop_all` 枚举全部边界，在副本调用 Trimesh 5.2.4，再核对原面未变、仅合并顶点属于指定损伤环的两片新增三角面。5 次重排顶点与面后都正确。直接全补 5 次均返回 False，面数却从 116 增至 120，两个内环均已关闭。外轮廓仍开着，返回值表示整体是否闭合。[15 行原始结果](out/repair.csv)仅适用于本例平面四边环。复杂非平面洞、补丁新增顶点或边界重复时应另作判断。

有尺寸族时可试 [CadQuery 的带标签草图](https://cadquery.readthedocs.io/en/stable/sketch.html)和工作平面，[版本](https://github.com/CadQuery/cadquery/releases)及[许可](https://github.com/CadQuery/cadquery/blob/master/LICENSE)可查。需表达装配活动范围再评估 [build123d 接头](https://build123d.readthedocs.io/en/latest/how_to/joints.html)。其 [旧版 0.10.0](https://build123d.readthedocs.io/en/v0.10.0/joints.html) 与[新版发布记录](https://github.com/build123d/build123d/releases)需分开锁定，[许可](https://github.com/gumyr/build123d/blob/dev/LICENSE)为 Apache-2.0。两者都未在本组执行，不为单个网格引入两套参数化前端。

## 第 4 轮 · 镜像方向和材质传递

用 [MikkTSpace 头文件](https://github.com/mmikk/MikkTSpace/blob/master/mikktspace.h)与 [glTF 2.0 规范](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes)核对副切线 `cross(N, T.xyz) * T.w`。[两块相邻镜像 UV 三角片](tangent.py)从 6 个几何点导出 8 个顶点。源 Blender 按面角计算副切线并换轴。按文件内 w 检查 12 个角全部一致，固定任一符号错 6 个角。[初版](explore/tangent_initial.csv)曾以文件中 V 增长方向直接判断，错报全部 12 角。核对本地导出器 `primitive_extract.py` 的 `V_out=1-V_in` 以及 [Khronos 的相关讨论](https://github.com/KhronosGroup/glTF/issues/2056)后用源面角作独立参照。[修订表](out/tangent.csv)保留原判据列。没有测法线图最终渲染。

继续查 [MaterialX 1.39 系列变更](https://github.com/AcademySoftwareFoundation/MaterialX/blob/main/CHANGELOG.md)、[glTF PBR 定义](https://github.com/AcademySoftwareFoundation/MaterialX/blob/main/libraries/bxdf/gltf_pbr.mtlx)、[官方烘焙脚本](https://github.com/AcademySoftwareFoundation/MaterialX/blob/main/python/Scripts/baketextures.py)及 [Apache-2.0 许可](https://github.com/AcademySoftwareFoundation/MaterialX/blob/main/LICENSE)。已有跨应用材质图才值得试。先锁定 [OpenColorIO 配置和版本](https://github.com/AcademySoftwareFoundation/OpenColorIO/releases)，保留数据图线性读取，[BSD-3-Clause](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/main/LICENSE)。已有 KTX 目标再查 [ktx create](https://github.khronos.org/KTX-Software/ktxtools/ktx_create.html) 的法线归一化与缩略层及[组件许可](https://github.com/KhronosGroup/KTX-Software/blob/main/LICENSE.md)。这三项未安装、未运行，不能宣称改善了当前输出。

## 后续检索与停止依据

| 轮次和检索意图 | 代表上游 | 取舍 |
|---|---|---|
| 第 5 轮，自动四边化和体素化能否直接保住地标 | [QuadriFlow](https://github.com/hjwdzh/QuadriFlow)、[Instant Meshes](https://github.com/wjakob/instant-meshes/blob/master/src/main.cpp)、[OpenVDB](https://github.com/AcademySoftwareFoundation/openvdb/blob/master/openvdb/openvdb/tools/MeshToVolume.h) | 重拓扑后需要新的形态键、UV 与特征对应。当前缺少可比较的角色母版，暂不接入 |
| 第 6 轮，通用修补能否替代指定环 | [PyMeshFix](https://github.com/pyvista/pymeshfix)、[CGAL 补洞接口](https://doc.cgal.org/5.0.3/Polygon_mesh_processing/group__hole__filling__grp.html) | 指定边界生成补丁可作为复杂洞备选，仍需上游给出设计意图。现有四边环已能处理，额外依赖与许可复核未带来新验收能力 |
| 第 7 轮，模板角色、纹理工具和替代展开器 | [CharMorph 素材许可](https://github.com/Upliner/CharMorph/blob/master/license.txt)、[Material Maker](https://github.com/RodZill4/material-maker)、[TexTools](https://github.com/franMarz/TexTools-Blender/blob/master/README.md)、[UVAtlas](https://github.com/microsoft/UVAtlas/blob/main/README.md) | 角色资产需逐底模核权，固定模板无法提供本件不可见轮廓。额外编辑器及另一展开库没有提供本轮缺失的真实视角、形态混合或设备像素证据 |

后三轮没有发现足以改变这批选型或补齐关键证据的工具。若以后取得授权角色、复杂缺口、既有 MaterialX 图或目标设备，再针对对应分支试验。开源项目与软件包版本只描述本次核对的对象，依赖、资产及再分发条款仍需按实际组合核查。

## 最小维护与复跑

1. 在现有部件记录加三类可选数据，分别保存形态组合、受保护顶点或边界、UV 与材质通道。仅为确实有该需求的物件填写。
2. 静态板保留现有发布方式。有键物件先跑 7 个权重，补洞先查指定环，纹理先看实际 GLB 的原层及目标缩略层。失败只重做第一次失真的操作。
3. 固定工具版本。升级先跑这里的 13 件合成 GLB 和数值表，通过再检查真实物件的留出视角、设备端和局部可见性。脚本仅覆盖本组条件，生产不需要维护完整试验矩阵。

Windows x64、Python 3.13.14。从本目录运行 `python -B -S replay.py`。入口使用本目录 .deps 和原 geometry/.deps，Blender 默认取原 blenderlab/.runtime，可通过 BLENDER_BIN 指向 4.5.5。若为干净副本，先执行以下安装命令。运行器会新建 .replay-UTC 目录并写入日志和哈希，原样本不变。哈希变化时需按 CSV 和输出内容解释。

~~~powershell
python -B -m pip install --target .deps --only-binary=:all: --no-deps -r requirements.txt
python -B -S replay.py
~~~
