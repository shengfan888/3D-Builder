# 证据与外部资料

本批按公开分类和研究方法逐项转译。下列来源支持所注明的动机，编号、检查卡、流程与阈值取舍均是本研究的设计。公开词表对齐未测任何识别器准确率。

## 属性表核对

| 来源 | 做了什么 | 造成的规则变化 |
|---|---|---|
| [VAW 官方项目](https://vawdataset.com/)及其[属性索引](https://github.com/adobe-research/vaw_dataset/blob/main/data/attribute_index.json)、[属性类型表](https://github.com/adobe-research/vaw_dataset/blob/main/data/attribute_types.json) | 逐个核对索引 0 至 619。类型表有 42 组、652 个位置、634 个不同字符串。按原样精确比对，32 个索引词未在类型表出现，46 个类型词未在当前索引出现 | 不能仅按类型表遍历。将活动、材质和经历分为可见特征与需要其他证据的假设。人的外观不用于推断身份、心理和其他不可见信息 |
| [PACO 的部件和属性定义](https://github.com/facebookresearch/paco/blob/main/docs/PACO_DATASET.md) | 按文档中的属性数组次序处理 55 个命名属性及 4 个保留项。没有把 4 项当作额外可辨属性 | 对象、所属部件、颜色、文字、标记和透光分别绑定。零标注或未验不能自动等同于没有 |
| [牛津 VGG DTD](https://www.robots.ox.ac.uk/~vgg/data/dtd/) | 成功读取官方 labels 压缩包，按联合标注路径的类别前缀提取，去重后按字母序得到 47 类 | 同一个纹理词可能来自图案、几何起伏或透孔。索引提供首查路径，不能直接决定制作方式 |

[706 行核对表](external_map.csv) = 620 + 59 + 47，含 4 个保留项。索引按零起点，编号仅在同一来源内有效。为保留原始顺序且不整表转载外部词汇，分发表仅含来源、序号与本研究的字段。VAW 有 407 项先按条件记录，128 项归入候选或补证，85 项限制断言。这是本次人工分派规则的统计，具体使用仍要结合上下文。部分词一词多义，保留的是首选入口。初版编号漏分三项，完整性断言指出 496、587、588 后补齐并重跑。类型表与索引并不完全重合，原因未查证。

[获取记录](sources.jsonl)含 SHA-256、UTC 和访问失败。执行 python -B evidence/fetch.py 及 python -B evidence/dtd.py 取得公开文字元数据，再运行 python -B evidence/map.py。先核验哈希再复用行号，若上游次序改变应重映射。网络超时的备用文件和未取得的 CUB 属性表没有计入分母。只读标签和文档，未下载这些资料集的训练图。[脚本输出](audit.log)可查数量。

## 外观与图像的证据边界

- [CIE 视觉外观测量框架](https://www.cie.co.at/publications/framework-measurement-visual-appearance)将颜色、光泽、表面纹理和半透明放在统一外观问题中。这里分别记录为 G、H、I 组，并将观察条件独立为 A 组。[NIST 珠光涂层研究](https://www.nist.gov/publications/color-measurements-pearlescent-coatings-0)支持检查随角度变化的色貌。
- [单张图的固有图像分离研究](https://people.csail.mit.edu/billf/publications/Recovering_Intrinsic_Images.pdf)讨论反射与光照成分分离。亮斑和暗线要列竞争解释。[KINS 遮挡研究](https://openaccess.thecvf.com/content_CVPR_2019/papers/Qi_Amodal_Instance_Segmentation_With_KINS_Dataset_CVPR_2019_paper.pdf)用于区分可见部分与完整形状的推断。
- [Visual Genome](https://visualgenome.org/api/v0/api_home)分别提供对象、属性和关系数据。这里把“谁在谁里面、哪一层反射了谁、谁随谁移动”写成带参照物的关系。密集对象的计数借鉴[UCF-QNRF](https://www.crcv.ucf.edu/research/data-sets/ucf-qnrf/)的独立点标注思路。
- [Khronos glTF 材质说明](https://www.khronos.org/gltf/pbr/)只用于界定可尝试的表达方式。[PBRT 的毛发散射](https://www.pbr-book.org/4ed/Reflection_Models/Scattering_from_Hair)和[次表面传播](https://www.pbr-book.org/3ed-2018/Volume_Scattering/The_BSSRDF)提示将方向响应、表面入光位置与出光位置分开。未从外观倒推出唯一着色参数。
- [TextOCR](https://openaccess.thecvf.com/content/CVPR2021/papers/Singh_TextOCR_Towards_Large-Scale_End-to-End_Reasoning_for_Arbitrary-Shaped_Scene_Text_CVPR_2021_paper.pdf)支持对自然场景文字独立检查。[Unicode 同形字符说明](https://www.unicode.org/reports/tr39/)支持区别视觉相同和逻辑字符串相同。
- [MVTec LOCO AD](https://www.mvtec.com/research-teaching/datasets/mvtec-loco-ad)区分结构和逻辑异常。这里将局部无缺陷、关系正确、组合合法和数量正确分别验收。保真记录和修复目标要先分开，可参考[欧盟文化遗产三维数字化原则](https://digital-strategy.ec.europa.eu/en/library/basic-principles-and-tips-3d-digitisation-cultural-heritage)。

## 后续反例用到的专门资料

- [莫比乌斯带](https://mathworld.wolfram.com/MoebiusStrip.html)用于查闭路与定向。可达性参考[运动规划与构型空间](https://msl.cs.illinois.edu/~lavalle/papers/KavLav08.pdf)，给定路径的全程相交参考[连续碰撞检测研究](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/12/Continuous-Collision-Detection-for-Elliptic-Disks.pdf)。本研究只算纸带、方格与简化路径反例。
- [视频帧间一致性](https://openaccess.thecvf.com/content_ECCV_2018/papers/Wei-Sheng_Lai_Real-Time_Blind_Video_ECCV_2018_paper.pdf)用于校对运动后再比较纹理。[CIE 时间调制资料](https://files.cie.co.at/Pubs/TN/CIE_TN_012_2021.pdf)提示区分实体状态、光源变化与采样。
- [双通道显示串扰](https://pmc.ncbi.nlm.nih.gov/articles/PMC5172160/)与[调焦和会聚的区别](https://pubmed.ncbi.nlm.nih.gov/21826254/)支持把左右眼的内容映射和最佳焦面拆开。[脸与花瓶的图底知觉研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC3071650/)提示多解读需观察者验证。本轮没有招募被试。
- [Blender 渲染通道说明](https://docs.blender.org/manual/en/latest/render/layers/passes.html)说明通道用途不一。本框架按交付要求定义透明处的取层规则，不把文档当作目标引擎已经通过的证据。[NIST 独立性检验说明](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/chistest.htm)用于区分边际与联合分布。本轮只构造已知计数反例，未推算实际生成器总体概率。
- [ILAC G8 决策规则资料](https://www.iasonline.org/wp-content/uploads/2025/09/ILAC_G8_09_2019.pdf)用于理解测量与判定的区别。P12 的区间法是有可信误差界时的本项目建议。具体合格标准仍由用途决定。

其他场景与地表、物体词表和变化数据源，分别见[场景](../scenes/SUMMARY.md)、[物件](../objects/SUMMARY.md)、[变化](../changes/SUMMARY.md)。
