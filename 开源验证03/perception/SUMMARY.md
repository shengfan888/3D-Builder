# 独立校色，防止把真实改色当成相机误差

**拍摄时在物体旁放独立标准色块。** 用专门的校准块拟合，冻结矩阵，再对未参与拟合的物体区域验色。即使训练色块与检查色块分开，只要两者都来自同一件被改色的物体，拟合也可能抹去真实变化。没有独立参考时，保留原始差异及照明不确定性。此时不宜据自动校色断定材质对错。

本组在 2026 年 12 月 11 日按纽约时间用本地 OpenCV 5.1.0 和 NumPy 2.5.5 复跑两次，生成 [4 条策略](findings.csv)。全部色块由固定随机种子生成，无真实相机、图片或商业色卡数据。

## 物体本身为何不能当校准卡

[程序](color.py)用 0.05 至 0.64 的线性 RGB 通道数值生成 36 个拟合色块和 12 个留出色块，物体另有 36 个拟合区和 12 个独立检查区。相机偏色用固定三通道混合矩阵模拟，材料改色将各通道分别乘 0.74、1.20、1.07。图卡单独受色光时将同样变化施于图卡，不改物体。两处留出卡复制相同的 12 个标准颜色，仅照明条件可能不同。这样可以隔离环境影响。

使用 OpenCV 的 `cv.ccm.ColorCorrectionModel`，指定线性 sRGB 参考、恒等线性化、三通道线性矩阵和 RGBL 距离，回读参与拟合的输入与参考数值。另用 NumPy 直接求最小二乘作对照。主表中的差为 0 至 1 量程下的平均绝对通道误差。物体对原色用于判断改动是否可见，物体对当前真值用于判断恢复是否准确。[全部 16 条](results/cases.csv)

| 条件 | 校准来源 | 同卡留出差 | 物旁留出差 | 物体对原色差 | 物体对当前真值差 |
|---|---|---:|---:|---:|---:|
| 未改色，偏机 | 不校准 | 0.049667 | 0.049667 | 0.038405 | 0.038405 |
| 未改色，偏机 | 独立卡 | 0.001247 | 0.001247 | 0.000925 | 0.000925 |
| 改色，偏机 | 独立卡 | 0.001247 | 0.001247 | 0.049388 | 0.001138 |
| 改色，偏机 | 物体自身 | 0.064649 | 0.064649 | 0.001177 | 0.049367 |
| 未改色，偏机，图卡另受色光 | 独立卡 | 0.001649 | 0.064534 | 0.054620 | 0.054620 |
| 未改色，偏机，图卡另受色光 | 独立卡最小二乘 | 0 | 0.064575 | 0.054115 | 0.054115 |

**两个失效点。** 在本组真改色试件中，用物体自身拟合后，原本应看到的差异降到独立卡方案的约 2.4%。同样的拟合对相机偏色的正控却看起来有效。独立图卡还要与物体共光。图卡单独受色光时，最小二乘在卡上可以交出零误差，物体仍偏约 0.054。把标准块贴近目标、检查局部反光和阴影、单独留出另一处参考才有辨别力。

本例刻意使被测变化与校准矩阵都可由线性变换表达。最小二乘在无噪声满秩正控上与真值的差舍入至八位小数为零。这里没有证据表明最小二乘在真实照片中普遍优于其他方案。像素剪切、自动局部映射、镜面和透明材质都可能破坏该假设。数值没有人眼可见阈值含义。

## 固定同一矩阵再查输出

对给定 RGB 顺序的 32 位浮点色块，用相同矩阵比较直接乘法、标准 sRGB 编码和通道互换后编码。分开切换 `setRGB` 与 `islinear`，共 [4 条](results/routes.csv)。

- `setRGB(False)` 时，两档 `islinear` 的输出相对直接线性乘法均差 0.25229372，相对编码参考仅差约 0.00000001。
- `setRGB(True)` 时，两档输出均更接近先互换红蓝、做矩阵运算、再复原红蓝后编码的参考。与通道正确的编码参考差 0.04564841。
- [5.1.0 实现第 270 至 312 行](https://github.com/opencv/opencv/blob/5.1.0/modules/photo/src/ccm/ccm.cpp#L270-L312)显示 `islinear` 分支先写线性值，后续编码并再次写回。颜色标志启用时也会在处理前后各互换一次通道。这解释了本机结果与[接口注释](https://github.com/opencv/opencv/blob/5.1.0/modules/photo/include/opencv2/photo/ccm.hpp#L258-L264)之间的差异。此处仅确认本版本、指定输入和配置。

**最小可用改法。** 对已明确解码为线性 RGB 的同类输入，取 `getColorCorrectionMatrix()` 后用行向量右乘做验收，输出图片时再按目标独立编码一次。此路径限本例的 3×3 线性和恒等线性化设置。相机文件若只有编码值，先查色彩配置和解码。升级 OpenCV 后重跑四条通道试件，不硬编码交换顺序。

## 查证过程与复跑

| 轮 | 目标和依据 | 取舍 |
|---|---|---|
| 1 | 寻找可在现有环境运行的独立校色工具。[OpenCV 示例](https://github.com/opencv/opencv/blob/5.x/doc/tutorials/photo/ccm/color_correction_model.markdown)、[版本](https://github.com/opencv/opencv/releases/tag/5.1.0)、[许可证](https://github.com/opencv/opencv/blob/5.x/LICENSE) | V01。先核可用接口，采用本机已有模块。自造色块无需内置色卡参考 |
| 2 | 区分采样问题与矩阵算法问题。[NumPy 最小二乘](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)及[许可](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | V02–03。补物旁留出和独立求解。图卡光线不同，换求解器仍会失败 |
| 3 | 复查初探时线性结果异常。[源码](https://github.com/opencv/opencv/blob/5.1.0/modules/photo/src/ccm/ccm.cpp#L270-L312)与[标准编码参考](https://www.w3.org/TR/css-color-4/#color-conversion-code) | V04。保留两档开关而且用独立公式交叉检查。主表取线性矩阵计算 |
| 4 | 复杂曲线是否能挽救缺少独立参考。[Colour 0.4.7 根多项式校正](https://colour.readthedocs.io/en/latest/generated/colour.characterisation.matrix_colour_correction_Finlayson2015.html)及[项目许可](https://pypi.org/project/colour-science/) | 没有新增采样证据。当前可控线性样本无需这项依赖，未安装 |
| 5 | [CIEDE2000 接口](https://colour.readthedocs.io/en/latest/generated/colour.difference.delta_E_CIE2000.html)能否替代独立参考 | 仍需可信 Lab 输入及观察条件。没有新增采样证据，未计算感知色差，停止扩展 |

在本目录运行，每次用新输出目录。仅使用相邻环境中的 OpenCV 与 NumPy。

~~~powershell
$env:PYTHONUTF8 = '1'
../../vision/.venv/Scripts/python.exe -B color.py --out check
~~~

[矩阵与脚本哈希](results/meta.json)、[第一次日志](run-01.log)、[第二次日志](run-02.log)、[复测主表](repeat/cases.csv)和[复测通道表](repeat/routes.csv)。两轮主表、通道表、环境记录逐对 SHA-256 一致。仅有同一组模拟数据，不能外推真实拍摄成功率。
