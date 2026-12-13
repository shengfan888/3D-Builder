# OpenCascade 直接网格化、STEP 中转和缓存对照

按[几何组尺寸](../geometry/SUMMARY.md)重新用解析实体建模，单位毫米。尝试判断孔径错误来自中转格式、离散精度还是进程状态。[母版](out/master.step)写入前和读回后均通过实体有效性检查，体积约 8566.830656 mm³，与[设计体积](out/source.json)一致。各自做 3 档线性偏差 × 4 档角偏差的三角化，STL 经 Trimesh 转米制 GLB 后读回，使用几何组的 398 点。这里复用了判据，没有另建独立裁判。

| 线性 mm | 角度 rad | 三角面 | 不合格点 | 条件 |
|---:|---:|---:|---:|---|
| 0.005 | 0.25 | 492 | 0 | 较细 |
| 0.05 | 0.7 | 228 | 0 | 兼顾本例预算和细节 |
| 0.05 | 1.5 | 180 | 27 | 小孔出错 |
| 0.2 | 2.5 | 136 | 97 | 两孔均受损 |

[27 行数据](out/cad.csv)含 12 对直接与 STEP 中转样本，以及 3 条缓存试验。直接与中转的三角面数量和异常点数量逐对一致，各有 8/12 满足本组几何要求。没有证据支持为了该样件再加一道 STEP 中转来改善成品。也没有测过 STEP 中的装配、命名、颜色、材质与精确曲面互操作。

**进程状态能改变结论。** 同一对象先细后粗，未清旧三角化的数据仍为 492 面，0 个错误。对实验副本执行 BRepTools.Clean_s 后，同样的粗参数只有 136 面，97 个错误。另起进程[四步复测](out/cache_repeat.csv)依次为粗 136、细 492、直接改粗 492、清缓存后粗 136。同组粗细各自的 GLB 哈希吻合。字段 fresh 指是否显式清理，与是否重新启动程序分开。若比较精度，分支应从相同的干净状态开始，再专测缓存复用。

[主脚本](cad_test.py) · [新进程复测](repeat.py) · [安装记录](logs/install.log) · [首轮](logs/cad01.log) · [追加](logs/repeat.log)。本机 Python 3.13.14，安装包 cadquery-ocp-novtk 与 cadquery-ocp-proxy 均为 8.0.1.1.0。先准备 geometry/.deps，以下在根目录的实验副本运行。

~~~powershell
& "$env:USERPROFILE/.local/bin/uv.exe" pip install --python (Get-Command python).Source --target cad/.deps --index-url https://mirrors.aliyun.com/pypi/simple --only-binary :all: cadquery-ocp-novtk==8.0.1.1.0 cadquery-ocp-proxy==8.0.1.1.0
python -S cad/cad_test.py
python -S cad/repeat.py
~~~

若未安装 uv，可使用同一 Python 的 pip 以 --target、--only-binary=:all: 安装上述两个固定包。
