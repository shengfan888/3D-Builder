# 采集到三维形体，哪些数据能支持复刻

**当前四图保留为造型参考。** 同一批特征删掉粗主体区，重投影误差反而从 0.576 降至 0.301 像素，37 个点全在右下角。下一笔开发投入优先用于查主体轨迹和独立尺。继续放宽建图参数、购买显卡或增加同源裁片，都没有解决此次证据缺口。

本组于 2026 年 12 月 11 日按纽约时间核对。共 [16 条可筛选策略](findings.csv)。实跑范围是 PyCOLMAP、OpenCV 和自写数值试件。神经网络、稠密重建和高斯渲染取自上游资料，未下载权重、未上传照片或数据库。下文将代码、权重、样本数据的使用条件分开。版本号指本地安装、已查发行标签或权重名称，主分支链接会随时间变动。

## 实拍反证

沿用[前批粗多边形](../../vision/run.py)和[两视图诊断配置](../../sparse/SUMMARY.md)。[脚本](probe.py)在每次运行的临时目录复制既有 SIFT 库，清掉旧匹配与几何，按特征中心保留描述子，重做六个图对的匹配、几何验证及建图。禁止颜色读取，原图无需在场。三组区域 × 两种近邻比值 × 两档最少内点共 12 个条件。建图总是允许双视图点，其他参数固定。正控是前批合成库的已知对应点，4 帧和 300 个至少三视图支持的点全部恢复。

| 区域 | 比值 / 最少内点 | 几何验证边 | 两端均在框内 | 闭三角 | 三维点 / 全在右下角 | 平均误差 px |
|---|---|---:|---:|---:|---:|---:|
| 全图 | 0.8 / 15 | 100 | 23 | 0 | 36 / 34 | 0.57574 |
| 粗框内 | 0.8 / 15 | 15 | 15 | 0 | 0 / 0 | 无模型 |
| 粗框内 | 0.8 / 8 | 72 | 72 | 0 | 0 / 0 | 无模型 |
| 粗框内 | 0.9 / 15 或 8 | 122 | 122 | 0 | 0 / 0 | 无模型 |
| 粗框外 | 0.8 / 15 | 78 | 0 | 0 | 37 / 37 | 0.30073 |
| 粗框外 | 0.9 / 8 | 164 | 0 | 3 | 47 / 45 | 0.34028 |

[全矩阵](results/matrix.csv)和[逐图对](results/pairs.csv)给出另外几组。六个有模型的条件都只注册图 5、6，从内存点轨迹回读，至少三视图支持的点均为零。右下角用前批事后划定区域，图 5 的 x 大于 900、y 大于 1180，图 6 的 x 大于 800、y 大于 1120。主体粗框可能含背景，也可能漏细部。用浮点坐标判断中心，未跑原图逐像素遮罩，边缘特征仍会采到周边纹理。

**怎么读这批数。** 闭三角要求三张照片的三个特征索引两两通过验证。零闭三角是预警，开放链仍可能建成轨迹。框外有三个闭三角也没有形成三视图点。全图给出的 23 条框内边与重匹配后的 15 条不同，最近邻候选和几何拟合都会变。表中 raw 是数据库实际保存的匹配。上游[写库代码](https://github.com/colmap/colmap/blob/main/src/colmap/controllers/feature_matching_utils.cc)会清空低于最少内点数的整对记录，因此框外比值 0.8 时把门槛从 15 降到 8，raw 也从 96 变成 120。不能据此称匹配器找到了 24 个新对应。

## 三个独立对照

| 疑问 | 实跑观察 | 怎样用 |
|---|---|---|
| 独立视角能否验证绝对大小 | [控制架试验](metric.py)用 8 个非共面控制点求三台相机位姿，前两台三角化，第三台只验物体。控制架所有轴标大 25%，物宽由 96 变 120 毫米，无噪声时留出角均值仍为 0。仅把物体深度拉长 25%，留出角变 9.326 像素。[每坐标噪声标准差 0.3 像素](metric.csv)时，正确和误标两组的留出角误差均约 1.223 像素 | 第三台相机与前两台共用一把错尺。验形另留角度，验尺另留一段独立实测长度，不得由同一份错误的打印比例推算。只做一组随机噪声对照，未检验真实检测器 |
| 遮罩完全准确能否补盲槽 | [三轴轮廓交集](silhouette.py)在 64³ 体素上恢复贯穿的方孔，却把 16³ 盲槽填入 4096 个体素。完整件顶投影误删一格会穿掉 64 个体素。[四例复投差均为零](silhouette.csv) | 只在完整、正确、对齐的轮廓约束下把交集当外形上界。对凹陷取深度或斜视纹理证据。自写正投影离散试件，不代表 Open3D 透视雕刻器的实测精度 |
| 统一接口后还会错在哪里 | [接口算例](interface.py)取相机点 (0.75, 0, 1) 米，射线长 1.25 米，错当光轴深度时同像素多出 0.25 米。把世界到相机的矩阵直接当反向矩阵，样例原点往返差 1.300054 米。[其余算例](interface.csv)含分层深度和透明度 | 保存位姿方向、轴、单位、焦距对应分辨率、深度定义和有效掩膜，测试中心点及离轴点。只做代数检验，跨软件联调仍需实际资产 |

## 给下一次采集的具体操作

1. **分清运动。** 绕静物移动相机时，稳定背景可辅助定姿，单独验主体覆盖。固定相机和转台时，背景与物体属于不同运动。把已量过的标记板固定在转台上，用可见编号角点解位姿，复核板和物体有无相对滑动。另保留未参与解算的物体长度。[ChArUco 教程](https://docs.opencv.org/4.x/df/d4a/tutorial_charuco_detection.html)支持部分遮挡，[标记单位说明](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)解释位移单位来源。平面解有歧义时加斜角或不同高度控制点。
2. **先记录原帧。** 保留拍摄时刻、相机、镜头、分辨率、原图到裁片的坐标变换。裁剪后同步更新主点，缩放连同焦距一起变换。沿两个当前不能衔接的角度补连续视图，另留一个完整角度区段。在相同帧数下比较均匀取样与主体清晰度和光流选帧，检查主体断轨和关键区域视差。纯转动也有光流。相邻帧和派生裁图不充当独立留出组。
3. **分别建掩膜。** 多件实例分编号，首尾各做独立传播，抽查消失回场、指缝、发梢和透明罩。人工确认后导出二值主体掩膜，软透明度另外保存。COLMAP 的子路径与原名保留扩展名后追加 `.png`，零为排除。OpenMVS 的 `.mask.png` 需要按去畸变后的实际图像重新对齐，明确设定 `--ignore-mask-label 0` 才按零过滤。先用一小组正确、全空及反向掩膜验证生效。抠图无法确定透明体后方的真实光路。
4. **判定是否继续。** 全图、主体、区外重匹配，分别查注册帧、主体三视图轨迹、三角夹角、关键局部的真实对应与留出误差。只能重建背景时止于参考图。存在可辨共同细节但传统方法断轨时，固定区域和特征集换一次学习匹配器。若重建已覆盖主体，再进入稠密融合。只有单图且允许创作时，单列生成候选和推断面。没有实测尺就报相对量或明确约定的设计尺寸。
5. **分用途交付。** 指定视域展示可试高斯表示，旋转资产需再验背面、遮挡和几何。命中检测交给另验过的代理几何，部件编辑保留对应关系。T 形接缝、孔和透明壳单独剖验。神经模型接入要在同一真实留出组提升目标部位、减少返修并满足设备成本，才值得做常驻适配。

## 分轮检索与取舍

以下轮次按所解问题归组。高价值增量以改变采集、判定、输入接口或采用条件为准。增加同类模型名、论文平均分和预览效果不计。最后两轮用新候选反查现有决策，均没有新增可独立验收的策略。

| 轮 | 查询意图及可核查的上游证据 | 结论和未采用项 |
|---|---|---|
| 1 | 遮罩在何时生效，验证边是否已过滤。[COLMAP 版本记录](https://github.com/colmap/colmap/blob/main/CHANGELOG.rst)、[本体许可](https://github.com/colmap/colmap/blob/main/doc/license.rst)、[遮罩及双视图文档](https://colmap.github.io/faq.html)、[MaskFeatures 源码](https://github.com/colmap/colmap/blob/main/src/colmap/controllers/feature_extraction.cc) | R01–02。直接复用前批库做负控。先查的匹配器文件没有定位写库逻辑，继续追到控制器辅助文件。仅增加双视图点无法支持本例主体 |
| 2 | 能否在遮挡下定姿、隔离多物体。[OpenCV 5.1.0 发行页](https://github.com/opencv/opencv/releases)、[许可证](https://github.com/opencv/opencv/blob/5.x/LICENSE)、[位姿 API](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html)、[SAM 2.1 版本与权重说明](https://github.com/facebookresearch/sam2)、[双向传播代码](https://github.com/facebookresearch/sam2/blob/main/sam2/sam2_video_predictor.py) | R03–05。OpenCV 4.x 教程作几何解释，本机使用 5.1.0。SAM 2 主仓与官方检查点 Apache 2.0，附属组件另列，未使用 SA-V 数据。手工四图不值得单为传播搭 GPU 环境 |
| 3 | 极少图如何起步，真实加载哪个权重。[LightGlue 权重说明](https://github.com/cvg/LightGlue#license)与[版本变量](https://github.com/cvg/LightGlue/blob/main/lightglue/lightglue.py)、[VGGT 发布说明](https://github.com/facebookresearch/vggt)、[实际下载地址](https://github.com/facebookresearch/vggt/blob/main/demo_colmap.py)、[DA3 换算表](https://github.com/ByteDance-Seed/Depth-Anything-3)、[单图权重](https://huggingface.co/depth-anything/DA3METRIC-LARGE)与[嵌套权重](https://huggingface.co/depth-anything/DA3NESTED-GIANT-LARGE) | R06–09。LightGlue 使用匹配的 SIFT 预处理和型号，SuperPoint 另有使用限制。VGGT 演示默认下载原始非商用版本，商用型号须[另申请](https://huggingface.co/facebook/VGGT-1B-Commercial)。[Omega](https://github.com/facebookresearch/vggt-omega/blob/main/LICENSE)采用非商用研究条款。DA3METRIC-LARGE 原始输出乘输入像素焦距除以 300 才得米，嵌套型号已经是米 |
| 4 | 从视频到网格有哪些独立失败点。[AliceVision 源码](https://github.com/alicevision/AliceVision/blob/develop/src/aliceVision/keyframe/KeyframeSelector.cpp)、[发行页](https://github.com/alicevision/AliceVision/releases)及[许可](https://github.com/alicevision/AliceVision/blob/develop/COPYING.md)、[OpenMVS 选项](https://github.com/cdcseacave/openMVS/blob/master/apps/DensifyPointCloud/DensifyPointCloud.cpp)、[标签比较](https://github.com/cdcseacave/openMVS/blob/master/libs/MVS/DepthMap.cpp)、[发行页](https://github.com/cdcseacave/openMVS/releases)及[许可](https://github.com/cdcseacave/openMVS/blob/master/LICENSE)、[Open3D 雕刻](https://github.com/isl-org/Open3D/blob/main/cpp/open3d/geometry/VoxelGrid.cpp)及[许可](https://github.com/isl-org/Open3D/blob/main/LICENSE) | R10–14。核到发行标签 AliceVision v3.4.0、OpenMVS v2.4.0、Open3D v0.20.0，源码核对使用开发分支，未逐版验证二进制。OpenMVS 最初在 Image.cpp 搜文件名未命中，改查深度导入与命令参数 |
| 5 | 略有先验时能否保留真值。[MapAnything 输入和权重差异](https://github.com/facebookresearch/map-anything)、[Apache 型号 2026-01-20](https://huggingface.co/facebook/map-anything-apache)、[COLMAP 坐标定义](https://colmap.github.io/format.html) | R15–16。普通示例使用 CC BY-NC 4.0 权重。有局部深度时可显式选择 Apache 型号。测试仅图像、加内参、再加真实深度三组。用 OpenCV 相机到世界位姿和光轴深度，真实米制先验才能标记为米制 |
| 6 | 改用二维面元、深度正则化能否跳过几何验收。[2DGS 深度选项](https://github.com/hbb1/2d-gaussian-splatting)及[许可证](https://github.com/hbb1/2d-gaussian-splatting/blob/main/LICENSE.md)、[原实现正则化](https://github.com/graphdeco-inria/gaussian-splatting)及[许可证](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md) | 无新增。均值和中值能改变融合表面，仍需独立剖面、相机和用途检查。两研究实现的非商用条款也需另行处理 |
| 7 | 替换稀疏匹配或最新单目模型能否消除独立实尺需求。[MASt3R](https://github.com/naver/mast3r)及[代码条款](https://github.com/naver/mast3r/blob/main/LICENSE)、[DUSt3R](https://github.com/naver/dust3r)、[MoGe 系列](https://github.com/microsoft/MoGe#%EF%B8%8F-license) | 首次合并查询连接失败，分项目重查。无新增。MASt3R 还要求核对训练集条件。MoGe 主代码 MIT，DINOv2 组件另列，权重 CC BY-NC-SA 4.0。预测公制量仍需独立验证。停止扩大同类清单 |

**两个容易漏掉的默认项**

- [TRELLIS.2 主仓](https://github.com/microsoft/TRELLIS.2)及[主模型](https://huggingface.co/microsoft/TRELLIS.2-4B)为 MIT。[实际配置](https://huggingface.co/microsoft/TRELLIS.2-4B/raw/main/pipeline.json)还要核对 [DINOv3](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m)、[RMBG-2.0](https://huggingface.co/briaai/RMBG-2.0)及所用渲染器。公开抠图权重限非商用，商用需另有授权。[预处理源码](https://github.com/microsoft/TRELLIS.2/blob/main/trellis2/pipelines/trellis2_image_to_3d.py)会先初始化抠图组件，输入已有非全不透明通道只跳过调用。外框取严格大于 204 的像素。样条 0、1、128、204、205、255 中有 5 个非零点，只有 2 个支持外框，低透明度附件可能在裁切前就失去边界保护。
- [gsplat 主线文档](https://docs.gsplat.studio/main/apis/rasterization.html)区分投影深度、沿射线距离、累积值和归一化期望。[发行标签](https://github.com/nerfstudio-project/gsplat/releases)可见 v1.5.3，[开发说明](https://github.com/nerfstudio-project/gsplat)另列 v1.6.0 变更，不能假定安装包包含主线选项。[gsplat](https://github.com/nerfstudio-project/gsplat/blob/main/LICENSE)与 [Nerfstudio](https://github.com/nerfstudio-project/nerfstudio/blob/main/LICENSE)主代码均为 Apache 2.0。前层 1 米半透、后层 3 米不透明时，加权期望 2 米处没有真实表面。[Nerfstudio 导出文档](https://docs.nerf.studio/quickstart/export_geometry.html)提供基于深度的 TSDF 路径和涉及法线的泊松路径。核过 [v1.1.5 发行页](https://github.com/nerfstudio-project/nerfstudio/releases)和[抽帧实现](https://github.com/nerfstudio-project/nerfstudio/blob/main/nerfstudio/process_data/process_data_utils.py)，只作为对照。

## 复跑和证据

在本目录执行。每次给出新的输出名称，已有文件不会覆盖。[依赖版本](../../vision/requirements.txt)和前批的 `sparse/trial/real.db`、`control.db`、`vision/run.py` 供第一项使用。前批便携压缩包没有数据库，独立数值试件可只用 NumPy 和 OpenCV 运行。

~~~powershell
$env:PYTHONUTF8 = '1'
$python = '../../vision/.venv/Scripts/python.exe'
& $python -B -u probe.py --out check
& $python -B metric.py --out metric-check.csv
& $python -B silhouette.py --out silhouette-check.csv
& $python -B interface.py --out interface-check.csv
~~~

[输入哈希与版本](results/meta.json)、[主日志](run-01.log)、[建图器原日志](probe-01.log)、[复跑日志](run-02.log)、[复跑建图器](probe-02.log)和[第二次结果](repeat/matrix.csv)保留于此。前批两库和引用脚本哈希未变。两次建图的矩阵、图对、元数据及三组数值结果逐对 SHA-256 相同。四张照片仍是一组材料，复跑没有增加独立样本。
