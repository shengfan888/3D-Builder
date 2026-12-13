import SwiftUI
import AVFoundation
import QuickLook
import Combine
import ImageIO

struct Thumbnail: View {
    let url: URL?
    var pixels = 250
    @State private var image: UIImage?
    var body: some View {
        Group {
            if let image { Image(uiImage: image).resizable().scaledToFit() }
            else { Image(systemName: "photo").foregroundStyle(Color.fir) }
        }
        .task(id: url) {
            image = nil
            guard let url else { return }
            let limit = pixels
            let result = await Task.detached(priority: .utility) { () -> CGImage? in
                guard let source = CGImageSourceCreateWithURL(url as CFURL, nil) else { return nil }
                let options: [CFString: Any] = [kCGImageSourceCreateThumbnailFromImageAlways: true,
                                                kCGImageSourceCreateThumbnailWithTransform: true,
                                                kCGImageSourceThumbnailMaxPixelSize: limit]
                return CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
            }.value
            if !Task.isCancelled, let result { image = UIImage(cgImage: result) }
        }
    }
}

struct ShootView: View {
    @EnvironmentObject private var model: AppState
    @Environment(\.openURL) private var openURL
    @State private var tutorial = false
    @State private var review = false
    @State private var help = false

    var body: some View {
        Group {
            if let active = model.active {
                let info = model.cameraInfo
                VStack(spacing: 6) {
                    HStack(spacing: 9) {
                        Button { model.inCamera = false } label: {
                            Image(systemName: "chevron.left").frame(width: 44, height: 44)
                        }.accessibilityLabel("暂离并保留照片组")
                        Text(active.title).font(.headline).lineLimit(1).truncationMode(.middle)
                        Spacer()
                        Text(model.taking ? "保存中" : "已存 \(active.count) 张")
                            .monospacedDigit().font(.subheadline.bold()).foregroundStyle(Color.fir)
                            .padding(.trailing, 12)
                    }.disabled(model.taking)
                    HStack {
                        RoutePicker(current: active.route, during: true) { r, index in model.changeGuide(r, index) }
                        Spacer()
                        Button { help = true } label: {
                            Image(systemName: "questionmark.circle").frame(width: 44, height: 44)
                        }.accessibilityLabel("拍不到或相机设置")
                        Button { model.toggleGuide() } label: {
                            Label(active.guideVisible ? "引导开" : "引导关", systemImage: active.guideVisible ? "viewfinder" : "eye.slash")
                                .font(.subheadline.weight(.medium)).frame(minHeight: 44)
                        }
                    }.padding(.horizontal, 12).disabled(model.taking)
                    ZStack {
                        Color.black
                        if info != nil {
                            Finder(session: model.camera.session, mark: active.guideVisible ? active.tip.mark : .none)
                                .allowsHitTesting(false)
                        } else if let problem = model.cameraIssue {
                            VStack(spacing: 15) {
                                Image(systemName: "camera").font(.title2)
                                Text(problem).multilineTextAlignment(.center)
                                HStack {
                                    Button("打开设置") {
                                        if let u = URL(string: UIApplication.openSettingsURLString) { openURL(u) }
                                    }
                                    Button("重新打开") { model.activateCamera() }
                                }.buttonStyle(.bordered).tint(.white)
                            }.foregroundStyle(.white).padding()
                        } else {
                            ProgressView("正在打开相机").tint(.white).foregroundStyle(.white)
                        }
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .clipShape(RoundedRectangle(cornerRadius: 17))
                    .padding(.horizontal, 8)
                    HStack(spacing: 7) {
                        VStack(alignment: .leading, spacing: 3) {
                            if active.guideVisible {
                                Text(active.tip.title).font(.headline).lineLimit(1)
                                Text(active.tip.note).font(.footnote).foregroundStyle(.secondary).lineLimit(2)
                            } else {
                                Text("引导已关闭").font(.headline)
                                if let info { Text("\(info.lens) · 请求 \(info.requestedSize)").font(.footnote).foregroundStyle(.secondary) }
                            }
                        }
                        .minimumScaleFactor(0.8)
                        Spacer(minLength: 0)
                        Button("看走位") { tutorial = true }
                            .font(.subheadline.bold()).frame(minWidth: 54, minHeight: 44)
                    }.padding(.horizontal, 16).frame(height: 63).disabled(model.taking)
                    ZStack {
                        HStack {
                            Button { review = true } label: {
                                Thumbnail(url: original(active, active.frames.last))
                                    .frame(width: 51, height: 51)
                                    .background(Color.oat, in: RoundedRectangle(cornerRadius: 12))
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }
                            .accessibilityLabel("回看最近两张原片")
                            .disabled(active.frames.isEmpty || model.taking)
                            Spacer()
                            Button(active.count == 0 ? "取消" : "结束") { model.finish() }
                                .font(.headline).frame(minWidth: 51, minHeight: 48)
                                .disabled(model.taking)
                        }
                        Button { model.snap() } label: {
                            ZStack {
                                Circle().strokeBorder(Color.fir, lineWidth: 3)
                                Circle().fill(Color.fir).padding(7)
                                if model.taking { ProgressView().tint(.white) }
                            }.frame(width: 74, height: 74).contentShape(Circle())
                        }.disabled(!model.canCapture).opacity(model.canCapture || model.taking ? 1 : 0.42)
                            .accessibilityLabel("拍一张")
                    }.padding(.horizontal, 32)
                    footer(active).frame(height: 23)
                }.padding(.bottom, 6)
                .sheet(isPresented: $tutorial) { Tutorial(route: active.route, start: active.step) }
                .sheet(isPresented: $help) { FieldHelp() }
                .sheet(isPresented: $review) { Recent(group: active) }
            } else { Color.linen }
        }
        .background(Color.linen.ignoresSafeArea())
        .modifier(WarningDisplay())
        .onAppear { model.activateCamera() }
        .onReceive(NotificationCenter.default.publisher(for: AVCaptureSession.wasInterruptedNotification, object: model.camera.session).receive(on: DispatchQueue.main)) { _ in
            model.sessionStopped()
        }
        .onReceive(NotificationCenter.default.publisher(for: AVCaptureSession.interruptionEndedNotification, object: model.camera.session).receive(on: DispatchQueue.main)) { _ in
            if model.inCamera { model.activateCamera() }
        }
        .onReceive(NotificationCenter.default.publisher(for: AVCaptureSession.runtimeErrorNotification, object: model.camera.session).receive(on: DispatchQueue.main)) { _ in
            model.sessionStopped()
        }
        .interactiveDismissDisabled()
    }

    private func original(_ group: Roll, _ frame: Frame?) -> URL? {
        guard let frame, let disk = model.disk else { return nil }
        return try? disk.original(group, frame)
    }

    private func footer(_ group: Roll) -> some View {
        let target = group.target.map { "结束后写入「\($0.name)」" } ?? "仅存本机"
        let file = group.frames.last
        let prefix = file.map { $0.short + "  ·  " } ?? ""
        let destination = model.standardSize ? "较小尺寸 · " + target : target
        let caution = file?.matchesRequestedSize == false
        return Text(prefix + (caution ? "尺寸有差异，请回看" : destination))
            .font(.caption).monospacedDigit().lineLimit(1).truncationMode(.middle)
            .foregroundStyle(caution ? Color.orange : Color.secondary)
            .padding(.horizontal)
    }
}

struct FieldHelp: View {
    @EnvironmentObject var model: AppState
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack {
            List {
                Section("现场遇到困难") {
                    Button("走不开或拍不全，改成沿着拍") { model.changeGuide(.along); dismiss() }
                    Button("被挡住或需要补细节") { model.changeGuide(.detail); dismiss() }
                    Text("两张对不上，在中间补一张。反光挡住细节时，小幅换个角度。靠近后变糊，先稍微后退。")
                    Text("背面够不着就跳过。物体挪动、拆开或翻面后，建议另开一组。")
                }
                Section("主摄输出") {
                    if let info = model.cameraInfo {
                        LabeledContent("请求上限", value: info.requestedSize)
                        LabeledContent("请求格式", value: info.requestedCodec)
                    }
                    LabeledContent("单张尺寸", value: model.standardSize ? "较小的支持尺寸" : "最大的支持尺寸")
                    Text("引导不会调整镜头、尺寸或画质。只有手动切换下面的选项才会重启相机。部分设备只有一种尺寸。")
                        .font(.footnote).foregroundStyle(.secondary)
                    Button(model.standardSize ? "恢复最大支持尺寸" : "拍摄报错时，改用较小尺寸") {
                        model.setStandard(!model.standardSize); dismiss()
                    }
                }
            }
            .navigationTitle("拍摄帮助").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("完成") { dismiss() } } }
        }
    }
}

struct Recent: View {
    let group: Roll
    @EnvironmentObject private var model: AppState
    @Environment(\.dismiss) private var dismiss
    @State private var preview: URL?
    var body: some View {
        NavigationStack {
            ScrollView {
                Text("点照片查看原文件。两张找不到共同细节时，在中间补一张。")
                    .foregroundStyle(.secondary).font(.subheadline).padding()
                HStack(alignment: .top) {
                    ForEach(Array(group.frames.suffix(2))) { frame in
                        if let disk = model.disk, let url = try? disk.original(group, frame) {
                            Button { preview = url } label: {
                                VStack(spacing: 7) {
                                    Thumbnail(url: url, pixels: 900).frame(maxWidth: .infinity)
                                    Text("第 \(frame.number) 张").font(.subheadline.bold())
                                    Text(frame.short).font(.caption).minimumScaleFactor(0.75)
                                    Text(frame.guideVisible ? "引导开" : "引导关").font(.caption)
                                }
                            }
                        }
                    }
                }.padding(.horizontal)
                if let frame = group.frames.last {
                    Text(frame.name).font(.caption).foregroundStyle(.secondary).padding()
                    if !frame.matchesRequestedSize {
                        Text("这张的实际尺寸与请求上限不同，详见本组核对记录。").font(.footnote).padding(.horizontal)
                    }
                }
            }
            .navigationTitle("最近拍摄").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("继续拍摄") { dismiss() } } }
            .quickLookPreview($preview)
        }
    }
}

