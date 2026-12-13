# 三维资产生产线 · Windows 单机试点

首个模板已跑通一只哑光陶杯的制作、返修、离线展示和本地收件。[打开验收版三维预览](示例/viewer.html) · [商品图](示例/product.png) · [实测和边界](reports/实测记录.md) · [生产 Skill](.agents/skills/produce-3d-asset/SKILL.md)

**先看权限范围。** 隔离的对象是经本入口派发的 AI 制作代码以及 Blender 和 Python 工作进程。控制器、浏览器核验程序、本地收件人和当前全权限 Codex 会话仍有宿主权限。单独的项目 Skill 不会改变这些权限。把生产任务交给模型时，只收它的文本提案，绝不能同时把宿主终端、任意编辑、桌面控制、外部 MCP 写入或收件命令开放给这个生产角色。

## 一次生产怎么使用

当前目录是第 06 批维护区。制作窗口按本目录的[项目 Skill](.agents/skills/produce-3d-asset/SKILL.md)理解订单。未安装全局 Skill，原来已打开的聊天未必会自动发现它。无需插件服务，无需改变用户级 Codex 配置。

**制作请求示例**

> 使用 $produce-3d-asset 按本单规格做一个 96 毫米高、有把手的哑光青瓷杯。请先考虑把手的开口、内腔和支撑。仅交回可由隔离入口处理的 Blender Python 提案文本。不要操作宿主文件或自行验收。

当前支持的真实模板见 [ceramic.json](ceramic.json)。它规定杯身与把手、尺寸、文件类型、体积上限以及视觉复核范围。可自由创作的内容受该模板约束。现有的图像理解、手办、网站双柜和场景等研究可作其他模板的依据，尚未直接开放为通用验收入口。

**平时的角色分配**

| 角色 | 持有的内容 | 可做的事 |
|---|---|---|
| 制作模型 | 本单要求和 Skill，模型端只输出文本 | 选择造型和表达，提出制作或修复方案。模型不持有收件按钮 |
| 本地控制器 | 项目只读基准、固定规则和每次新建的身份 | 独立执行权限预检、派发、封存和核验。控制器命令只由可信操作者发起 |
| 隔离制作进程 | 只读的本单规格、Skill 和提案，以及本轮工作目录 | 在当前目录建立 cup.blend 和 cup.glb，终止后失去该身份 |
| 核验与收件 | 封存的模型、独立读回结果、截图、复核记录 | 通过后仅在本地新建版本。外观需要实际复核，不自动对外发布 |

## 可以直接执行的入口

下列 PowerShell 命令从仓库根目录执行。环境准备见 [运行说明](../docs/运行与复核.md)。命令适用于可信维护端，勿把它们作为生产模型的任意终端能力。使用 `-I` 减少 Python 用户环境和导入路径的干扰，`-B` 避免写本地字节码，`-X utf8` 保证中文输出。

```powershell
# 仅在原任务库仍存在时验证原收件记录。新克隆请使用下方 test 和 demo
python -I -B -X utf8 production06/desk/review.py cup-cea65b7cef20437a

# 独立重跑文件权限和进程边界实测
python -I -B -X utf8 production06/run.py test

# 从已经修过的陶杯示例重新制作一份，新建订单，不覆盖旧件
python -I -B -X utf8 production06/run.py demo
```

每次制作都会先测权限。控制器输出 `ORDER` 路径，最后一段是本次订单号。制作完成后停在视觉复核。先实际查看订单下的 `product.png`、`viewer.html` 和 `rotated.png`。复核工具默认只读状态。带 `accept` 时根据四条验收要求逐项确认，填写实际观察才会本地收件。带 `reject` 时可提交具体问题。

```powershell
$job = '换成本次输出的订单号'
python -I -B -X utf8 production06/desk/review.py $job
python -I -B -X utf8 production06/desk/review.py $job accept
```

**已有 AI 生成的提案时**，由可信操作者将纯代码另存为自己的 UTF-8 文本文件。在 PowerShell 中仅把内容当作标准输入。不要在宿主 Python 直接打开提案执行。提案在隔离进程内能读取 `order_json`、`skill_text` 和自身文件位置。示例源是[陶杯生成代码](ceramic.py)。

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new()
Get-Content -LiteralPath '.\proposal.txt' -Raw -Encoding utf8 | python -I -B -X utf8 production06/run.py proposal
```

**返修。** 发现观感问题时运行 `python -I -B -X utf8 production06/desk/review.py $job reject`。已由比较器判为不符的任务无需重复退回。把改过的提案以同样方式交给 `production06/run.py repair $job`。只有原任务的必需项明确失败或有具体复核退回时才受理。首版后同一原因只修一次，累计最多两次。返修预留在上轮目录以排除重复提交。异常或超时先看 `stopped.json`、执行令牌和实际文件，不能为重试覆盖旧结果。若在预留或收件时被强制中断，需维护方先核对，不自动续写。

## 实际落盘与成本

- 框架、规则和项目 Skill 在 `3D-Builder\production06`。原第 03 批检查器照常复用。第 04 批流程、旧安装与项目配置未改。
- 同级目录 `3D-Builder-Runs` 存放所有运行数据。`runtime` 仅在首次从已有 Blender 4.5.5 复制约 926 MB 的运行文件。这样无需改原 Blender 的权限，后续按引用复用。每个进程另有临时身份及工作文件。
- `jobs` 下每轮有独立目录。`producer\input` 是只读输入，`producer\work` 是可写区，`sealed` 是收回的两个模型文件。`inspection` 和 `joint-check` 使用另外的身份。控制器只认由核验进程和正式检查程序产生的回执。
- `tests` 保留非生产探针和反例。`accepted` 只收已核验的版本。以 `local-release.json` 为最终收件记录，`ready.json` 只表示复核前状态。
- 依赖本机 Windows x64、NTFS、Python 3.13、项目已有 Blender 4.5.5、Node、web/node_modules、Chrome 或 Edge。入口复用原装工具，不自动下载或更新。离线预览自身嵌入模型和 Three.js，可单独复制，浏览器需支持 WebGL。
- 没有常驻服务、后台定时任务或新建系统账户。每轮新建的 AppContainer 配置文件按正常和异常退出路径释放。宿主进程被强制终止时仍需排查未释放的临时项。未改全局防火墙、全局沙箱、其他工程或用户级 Skill。

## 维护与限制

Windows 启动方式采用[微软 AppContainer 启动接口](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer)和[进程属性](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute)。只给工作进程提供受限的运行工具读取能力，另以每次随机身份授权任务目录。启动时先挂起，核对令牌后再执行。正式入口没有无隔离回退路径。实测采用普通 AppContainer，不能保证 Windows 对其他默认可访问资源一概不可见。日志中未成功的回环连接只证明本次观察结果，不能替代网络审计。

生产方只能通过本入口发送提案。不要把拥有全权限的 Codex 聊天、其他宿主账户或外部连接器也视为已受限。浏览器验收只加载控制器生成的固定页面，未开放对任意 HTML 或脚本的预览。第三方提供的可执行工程仍按不受信内容对待。不要在高权限会话中启用其中的自动脚本。

这是单机试点。它没有独立签名服务、宿主防篡改、全盘写入配额、跨机器并发或自动上线功能。用户仍有权维护自己的工作区。若要对任意拥有该 Windows 用户完整权限的程序实施强制限制，需要独立系统身份或独立环境，不能通过项目文件自证安全。
