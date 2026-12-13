# 实拍局部信息能否转成可编辑母版

## T01　半径锁定前再查一个方位

[CGAL Efficient RANSAC](https://doc.cgal.org/latest/Shape_detection/index.html) 允许提取圆柱的轴线、半径及支持点。这里用 Python 标准库构造截面反例，未运行 CGAL 或拟合真实点云。

真圆心 (0, 0)、半径 10 mm。候选圆心 (−10, 0)、半径 20 mm，两圆在正 X 方向相切。对真圆 −5° 到 5° 每隔 0.5° 取一点，比较到候选圆的径向距离和法向夹角。示例容差 0.02 mm、3° 下，[21 点全过](out/arc.csv)，最大值为 0.019036 mm、2.5°。留出的 90° 点相差 5.857864 mm、45°。这说明局部点数多也可能无法排除错误半径。写入参数母版前，要另量直径或用不同方位实测截面排除其他候选。只有原短弧时保留造型草案。

## T02　薄片先确认旧 UV 的来源

[Blender 4.5.5 面角转移选项](https://github.com/blender/blender/blob/v4.5.5/source/blender/makesrna/intern/rna_modifier.cc#L622-L650) 支持最近面插值。本例使用 `POLYINTERP_NEAREST`。两张 20 mm 方片分处 0 和 1 mm，朝向相反。下片 U 从 0.05 增至 0.40，上片 U 从 0.95 降至 0.60，V 随 Y 增加。每片目标为内缩的四个三角形，12 个面角共用 5 个顶点。[Blender 脚本](uv.py) 将转移结果写入 GLB，退出后由[独立脚本](run.py) 按位置识别目标并换算轴向和 V，核对逐角 UV，容差 1e−5。

| 条件 | 下片高度 | 可用源面 | 下片串面 | 上片串面 |
|---|---:|---|---:|---:|
| [基线](out/near.glb) | 0.2 mm | 两面 | 0/12 | 0/12 |
| [只移动下片](out/shift.glb) | 0.6 mm | 两面 | 12/12 | 0/12 |
| [原位限定来源](out/split.glb) | 0.6 mm | 每片只取同侧 | 0/12 | 0/12 |

上片固定在 0.8 mm。[逐角统计](out/uv.csv)显示分开取源后最大 UV 分量误差为 9.1e−8。仅适用于已有明确来源的表面，未测纹理像素、弯曲面或接缝。若对应关系无法确认，退回重新展开和重烘。

## 复跑

在本目录执行 `python -B -S run.py replay01`，参数须为尚不存在的直接子目录。默认使用工作区 blenderlab 下的 Blender 4.5.5，也可设 `BLENDER_BIN`。本机 [out](out/) 与 [check](check/) 两次运行的两张 CSV 和三个 GLB 均逐字节一致。初次用 `ACTIVE` 选择源层被拒，见[试探日志](probe/blender.log)，已显式选 `Print`。两次[正式导出日志](out/blender.log)末尾均报告 18 个内存块未释放，进程正常退出，未定位原因。每次单独启进程，未验证长期会话。
