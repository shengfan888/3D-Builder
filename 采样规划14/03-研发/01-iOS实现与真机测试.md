# 技术方案与个人 iPhone 测试

> 本页记录第 14 轮的设计和验证。当前 iPhone 工程见 [第 18 轮测试版](../../iPhone试拍18/README.md)。

阶段建议　先以不依赖平台的策略文件、项目记录和交互原型校对现场动作，再用一个 iOS 工程验证相机和数据通路。本轮没有创建或签名可安装的 iOS 应用。当前工作站为 Windows，未连接 Mac 和 iPhone。产品方案不依赖付费会员、后端、订阅服务或设备专有深度能力。

## 先决定实时框线在哪里出现

|方式|引导能力|画质和权限边界|采用条件|
|---|---|---|---|
|系统相机独立拍摄，再回应用导入|应用内先看示意图和清单，回到应用分配照片|沿用用户熟悉的拍摄设置。外部拍摄时本应用没有可绘制的系统相机预览层。导入文件可能经过转码|首版必须保留。优先用于特殊镜头、微距、系统计算摄影、需要的格式或内置拍法画质不达标时|
|自有 AVFoundation 相机|实时框线、动作提示和快门可以并存|预览图层独立，应用必须自己配置相机会话。初始化默认值由相机模块持有，不能承诺结果与系统相机逐像素一致|用于验证现场漏拍是否减少。开关辅助不得更改同一内置会话的拍摄设置|
|离线网页样机|演练规则、图示、跳转和复拍|没有相机权限，不生成原片或真实项目|Windows 当前可评审，不能当作真机成像验证|
|视频分析、AR 或点云|将来可能提供更强的位置提示|附加流、分辨率、运行负荷和坐标映射都须重新验证|独立实验。首版不启动 ARKit，不要求 LiDAR，不在普通拍照会话并行跑跟踪|

建议把首个候选工程目标设为 iOS 17 或更高，方便采用旋转协调 API。实际最低版本由测试 iPhone 决定。如果手机较旧，先跑导入清单和兼容相机方案。选定工具链前核对 [Xcode 与 macOS、设备系统的兼容表](https://developer.apple.com/support/xcode/)。Apple 的 [AVCam 示例](https://developer.apple.com/documentation/avfoundation/avcam-building-a-camera-app) 用于理解会话与预览分工，示例本身的系统要求不等同于本应用的最低版本。

## 一个工程，六个职责

|职责|输入与输出|不能越过的边界|
|---|---|---|
|项目与收件|项目、物体、场次、摆位、批次、来源、复拍记录和文件引用|不直接启动相机，不解释采集备注中的命令|
|策略与待办|读取随应用发布的版本化 JSON，输入标签和槽位，输出下一动作、图层枚举、建议及原因|纯函数，不持有捕获设备引用。禁止脚本、在线模板热替换和自动改设置|
|相机服务|串行隔离的会话控制、授权、能力枚举、快门请求、原始回调和错误|只有明确的相机操作及设备中断恢复能触发受控配置。相机未授权时不阻塞项目|
|预览与辅助层|预览连接、有效区域、方向和只读提示模型|只画矢量，触摸穿透，不访问文件写入接口，不持有设备配置锁|
|照片落盘与回看|原始文件数据、请求快照、摘要、缩略图、待核状态|恢复逻辑不自动采用。缩略图和增强图不能替换原片|
|导出与桌面接收|冻结版本、分用途文件和清单、回读校验、缺口列表|采集包无执行权。桌面新增独立接收器，主责审查后再交生产入口|

优先用 Swift、SwiftUI、一个 UIViewRepresentable 承载 AVCaptureVideoPreviewLayer、自有矢量图层和 Foundation 文件接口。界面状态在主线程更新，相机会话操作在单一串行执行域，存储和缩略图另行调度。首版无需服务端、网络、实时视觉模型、第三方相机 SDK 或插件平台。

## 采集时序和不变条件

1. **明确进入拍摄后才请求权限。** 仅请求视频设备访问，写明 NSCameraUsageDescription，例如“用相机记录当前物体的不同角度，照片保存在本机项目中”。首版不采音频，不请求麦克风、定位或相册全库写权限。首次拒绝保留“选择文件”和“查看拍摄卡”。[Apple 访问请求](https://developer.apple.com/documentation/avfoundation/avcapturedevice/requestaccess(for:completionhandler:))
2. **建立最小会话。** 一个后置输入、一个 AVCapturePhotoOutput 和预览层。进入前查可用物理镜头、格式及支持的分辨率，初始化正常拍照配置并展示实际能力。首版优先固定一个受支持的主摄输入。不能用系统相机的设置作默认等价承诺。只有明确的相机控件可请求更改。系统自动曝光与对焦随环境正常变化要记录，不由提示模块纠正。
3. **把配置基准与引导隔离。** 相机模块在能力协商时给出明确的配置快照。按当前格式 supportedMaxPhotoDimensions 选可用的输出上限。每次快门生成独立 AVCapturePhotoSettings，显式指定符合上限的尺寸，不能假设设置对象默认是最大值。质量优先级不得超过 output 的能力。快门后从返回文件读尺寸和格式再比。若能力不满足，提供显式选择或系统相机路径，不静默降级。[输出尺寸](https://developer.apple.com/documentation/avfoundation/avcapturephotooutput/maxphotodimensions) · [单次请求尺寸](https://developer.apple.com/documentation/avfoundation/avcapturephotosettings/maxphotodimensions) · [质量上限](https://developer.apple.com/documentation/avfoundation/avcapturephotooutput/maxphotoqualityprioritization)
4. **框线只属于屏幕。** AVCaptureVideoPreviewLayer 与覆盖视图同父容器，优先 resizeAspect。预览层后面的照片输出不经过 UI 合成。SwiftUI 辅助层使用 allowsHitTesting(false)，UIKit 装饰视图关闭交互。条幅放在画面外。不得使用屏幕截图、视频帧抓图、图片重绘、滤镜或拍后附加水印保存照片。
5. **快门先记意图。** 分配 attemptID，把 projectID、objectID、poseGroup、batchID、slotID、role 和配置摘要绑定至本次请求，维护请求 uniqueID 与 delegate 的映射。回调按请求查表，禁止读取当前选中的槽位来决定归属。首版同一时刻一笔未完成快门，连点给出保存中反馈。退出界面不撤销已发出的写入。
6. **保留交付字节。** 在 didFinishProcessingPhoto 中取 fileDataRepresentation() 返回的数据，直接写同卷临时文件，读回验证长度、摘要、文件类型与方向，原子移入对象目录。收到 capture 终态并确认所需资源完整后才提交清单。回调错误、数据为空、相同 ID 重入都不能推进进度。预览图只供浏览。[Apple 保存流程](https://developer.apple.com/documentation/avfoundation/saving-captured-photos) · [AVCapturePhoto](https://developer.apple.com/documentation/avfoundation/avcapturephoto)
7. **分清输入原件的含义。** 对内置拍摄，原件指本次 PhotoOutput 交付的数据。对文件导入，原件指选择器实际交付的数据。优先从“文件”拷贝本地对象，保留原名与字节。必要时通过 PhotosPicker 选择，偏好 current 表示，报告编码、尺寸和来源。当前表示仍可能是已编辑或转换版本，未对上源文件摘要时只称“导入版本”。RAW 与配对文件以后按同一次尝试分资源处理。云端文件不可读时保留待导入，不接受缩略图替代。[Apple Photos Picker 转码说明](https://developer.apple.com/videos/play/wwdc2023/10107/?time=688) · [照片资源接口](https://developer.apple.com/documentation/photos/phassetresourcemanager)
8. **中断可恢复。** 进入后台先写未完成状态，停止预览和昂贵任务，恢复前重新检查授权、会话错误和设备能力。检测到镜头、尺寸或姿态变化时由用户确认是否新开批次。磁盘空间不足不降低画质换取成功。清理只针对可重建缓存。若引导增加持续负担，先去掉复杂叠层，最后只留图外文字并告知原因。

### 坐标契约

- 模板里的归一化构图坐标以**已定向的实际预览内容矩形**为基准，左上角为原点，向右和向下为正。以宽高 W、H 的容器显示 a、b 比例的画面，适配时取 s = min(W/a, H/b)，内容尺寸 w = a×s、h = b×s，居中偏移为 ((W−w)/2, (H−h)/2)。点 (u,v) 投至偏移加 (u×w,v×h)。忽略留边区域的点击。预览 390 × 600 显示竖向 3∶4 时内容为 390 × 520，上下各 40 点。
- 来自相机 metadata 的区域使用预览层 [layerRectConverted(fromMetadataOutputRect:)](https://developer.apple.com/documentation/avfoundation/avcapturevideopreviewlayer/layerrectconverted%28frommetadataoutputrect%3A%29)，反向映射用对应反函数。对焦点走设备坐标转换。不要同时手算和调用 API 导致重复旋转。照片像素和 metadata 坐标分别处理。
- 屏幕旋转、镜头或布局变化时重新取预览连接的旋转、镜像与有效视口。分别管理预览和拍照方向，参见 [RotationCoordinator](https://developer.apple.com/documentation/avfoundation/avcapturedevice/rotationcoordinator)。旋转未稳定时撤下定位线。拍照用按下时的方向，原文件只读，EXIF 方向用于显示。
- 预览和成片可能存在视场差异。带框标定板在中心、四边、四角逐点比较。不能证实映射时仅显示留边和动作参考，不把框写成像素真值或自动分割结果。若以后选择 fill 裁切，重新测可见区域，不能沿用 fit 公式。
- 首版不装视频分析输出，优先比较有无叠层的相机配置和细节。若加分析，只读低频样本、繁忙时跳帧、过热时停分析。新增输出本身也可能改变会话能力，需重复全套对照。[Apple 帧丢失技术说明](https://developer.apple.com/library/archive/technotes/tn2445/_index.html)

## 没有付费开发者会员时怎么上机

Apple 允许个人 Apple 账户通过 Xcode 的 Personal Team 在自己的设备上测试。按当前[账户说明](https://developer.apple.com/help/account/basics/about-your-developer-account)，最多 10 个 App ID 和 3 台登记设备，登记有效期 7 天，每设备最多 3 个个人测试 App，安装配置文件自签发起 7 天有效。到期重新构建安装。此通路不提供给他人通用安装的 IPA，也不把 [TestFlight](https://developer.apple.com/testflight/) 作为免费分发途径。

1. 在可用 Mac 核对 Xcode、macOS 和真实 iPhone 系统兼容性。没有 Mac 时继续验证 HTML、策略与数据协议。完全没有或不使用 Apple 账户时，iOS 本机签名所需条件未满足。
2. 工程实现后，Xcode 设置中添加本人 Apple 账户，选择 Personal Team、唯一且长期固定的 Bundle ID、自动签名，在 Signing & Capabilities 里保持最少能力。不要把账户、密码、证书或签名文件写入项目。
3. 先连接并配对解锁的 iPhone，按提示信任 Mac。需要时在设置的隐私与安全性里打开开发者模式，重启后再次确认。选择这个物理设备为目标并 Run。[Apple 真机运行步骤](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices) · [开发者模式](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device)
4. 首次安装记录机型、系统、Xcode 版本、构建号、策略版本、签发与预计到期日。先用无价值样本走完拒权、导入、实拍、导出和回读。模拟器和网页仅验证界面与数据，镜头、对焦、画质和发热要在真机上判断。
5. 每次现场工作结束就导出到应用容器之外并回读。建议第 5 天检查续签，第 6 天备份并用同一身份和 Bundle ID 重新运行。到期或设备更换不保证容器数据还能访问。不要先卸载或改变标识。用试验项目实际演练一次重装与从独立备份还原。
6. 没有可靠 Mac 续签条件或需要多人长期测试时，先用系统相机加离线拍摄卡维持收集，另行评估付费测试分发。勿把团队共享账号、陌生签名服务或未验证安装包设计成工作流。
