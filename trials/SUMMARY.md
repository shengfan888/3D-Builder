# 同源双 Agent 交付

[实验前的任务原文](预登记.md)保留共同要求和 B 组追加检查卡。两名子代理使用独立上下文和各自的目录，处理完全相同的 input.blend。要求只把 dot0 改红，dot1 继续为蓝，保留几何、热点、标识和可编辑副本，发布件隐藏辅助网格。两组都允许调用 Blender 三次。

| 条件 | Blender 调用 | 子进程合计 | dot0 线性 RGB | 结果 |
|---|---:|---:|---|---|
| A，明确交付要求 | 2 | 2.77 秒 | 1, 0, 0 | BLEND、GLB、网页均通过 |
| B，另加短检查卡 | 3 | 4.12 秒 | 0.8, 0.035, 0.035 | BLEND、GLB、网页均通过 |

两组 dot1 保持 (0.035, 0.12, 0.8)。本次无精确色值要求。色号敏感的需求要另设空间、值和容差。B 多跑了一次独立校验。耗时只计算工具进程，未计模型思考、代码编写和网络等待。一次配对不能估计提示词效果或成本分布。A 也自行做了检查，两组实际策略存在重叠。

- A 的[执行记录](A/operations.md)和[交付脚本](A/deliver.py)，B 的[命令记录](B/commands.log)、[编辑](B/edit.py)和[验证](B/verify.py)。
- [统一评审器](check.py)重新打开两份工程和两份 GLB，核对几何采样、属性、位置、色值及源文件哈希，见[逐件表](independent.csv)和[详细记录](independent.json)。[网页脚本](read_web.mjs)和[读回](web.json)使用最终文件。网页侧是读取材质及对象，不包括实际网站交互，点击试验另见[双柜组](../web/SUMMARY.md)。
- 复核可重复，不能以重放相同脚本当作增加 Agent 样本。若追加试验，应重新分派独立任务并预先约定统一的验收口径。保留本轮输入和交付副本。

以下命令在根目录的副本中执行，依赖相邻 Blender 与网页环境。

~~~powershell
Push-Location blenderlab
python -c "from run import run; run('trials',False,'../trials/check.py',[])"
Pop-Location
Push-Location web
node ../trials/read_web.mjs
Pop-Location
~~~
