@preconcurrency import AVFoundation
import Foundation
import UIKit
import SwiftUI

struct Exposure {
    let bytes: Data
    let request: CaptureInfo
    let time: Date
}

// One outstanding request. All mutations, including terminal callbacks, rejoin the same queue.
final class Camera: NSObject, AVCapturePhotoCaptureDelegate, @unchecked Sendable {
    let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "FrameKit.camera", qos: .userInitiated)
    private let output = AVCapturePhotoOutput()
    private var device: AVCaptureDevice?
    private var rotation: AVCaptureDevice.RotationCoordinator?
    private var codec = AVVideoCodecType.jpeg
    private var stopAfterShot = false
    private struct Request {
        let id: Int64
        let info: CaptureInfo
        let started: Date
        let callback: CheckedContinuation<Exposure, Error>
        var data: Data?
        var failure: Error?
    }
    private var active: Request?

    private func setUp() throws {
        if device != nil { return }
        guard let rear = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back) else {
            throw CaptureIssue.message("请在有后置主摄的 iPhone 上试拍。模拟器可查看拍法。")
        }
        let input = try AVCaptureDeviceInput(device: rear)
        session.beginConfiguration()
        defer { session.commitConfiguration() }
        guard session.canSetSessionPreset(.photo), session.canAddInput(input) else {
            throw CaptureIssue.message("无法配置主摄，请关闭其他相机后重试。")
        }
        session.sessionPreset = .photo
        session.addInput(input)
        guard session.canAddOutput(output) else {
            session.removeInput(input)
            throw CaptureIssue.message("此设备不能使用照片输出。")
        }
        session.addOutput(output)
        device = rear
        rotation = AVCaptureDevice.RotationCoordinator(device: rear, previewLayer: nil)
        output.maxPhotoQualityPrioritization = .quality
        if output.isAutoDeferredPhotoDeliverySupported { output.isAutoDeferredPhotoDeliveryEnabled = false }
        codec = output.availablePhotoCodecTypes.contains(.hevc) ? .hevc : .jpeg
    }

    private func describe(angle: CGFloat) -> CaptureInfo {
        let d = output.maxPhotoDimensions
        return CaptureInfo(lens: "后置主摄 1×", requestedSize: "\(max(d.width,d.height))×\(min(d.width,d.height))",
                           requestedCodec: codec == .hevc ? "HEIC" : "JPG", rotation: Double(angle), quality: "quality")
    }

    func start(standard: Bool) async throws -> CaptureInfo {
        try await withCheckedThrowingContinuation { continuation in
            queue.async {
                do {
                    try self.setUp()
                    self.stopAfterShot = false
                    if !self.session.isRunning {
                        // Read the active format AFTER the photo preset has been committed.
                        guard let sizes = self.device?.activeFormat.supportedMaxPhotoDimensions,
                              let best = sizes.max(by: { Int($0.width) * Int($0.height) < Int($1.width) * Int($1.height) }),
                              best.width > 0 && best.height > 0,
                              self.output.availablePhotoCodecTypes.contains(self.codec) else {
                            throw CaptureIssue.message("无法确认当前主摄的输出尺寸或编码。")
                        }
                        let selected = standard ? sizes.min(by: { Int($0.width) * Int($0.height) < Int($1.width) * Int($1.height) }) ?? best : best
                        self.output.maxPhotoDimensions = selected
                        self.session.startRunning()
                    }
                    guard self.session.isRunning, !self.session.isInterrupted else {
                        throw CaptureIssue.message("相机暂时被占用，请稍后重试。")
                    }
                    continuation.resume(returning: self.describe(angle: 90))
                } catch { continuation.resume(throwing: error) }
            }
        }
    }

    func stop() {
        queue.async {
            if self.active != nil { self.stopAfterShot = true }
            else if self.session.isRunning { self.session.stopRunning() }
        }
    }

    func take() async throws -> Exposure {
        try await withCheckedThrowingContinuation { continuation in
            queue.async {
                guard self.active == nil, self.session.isRunning, !self.session.isInterrupted,
                      let connection = self.output.connection(with: .video), connection.isActive else {
                    continuation.resume(throwing: CaptureIssue.message("相机尚未就绪，请稍后再拍。")); return
                }
                let angle = self.rotation?.videoRotationAngleForHorizonLevelCapture ?? 90
                guard connection.isVideoRotationAngleSupported(angle) else {
                    continuation.resume(throwing: CaptureIssue.message("请把手机竖直后重试。")); return
                }
                connection.videoRotationAngle = angle
                let settings = AVCapturePhotoSettings(format: [AVVideoCodecKey: self.codec])
                settings.photoQualityPrioritization = .quality
                settings.maxPhotoDimensions = self.output.maxPhotoDimensions
                self.active = Request(id: settings.uniqueID, info: self.describe(angle: angle),
                                      started: Date(), callback: continuation)
                self.output.capturePhoto(with: settings, delegate: self)
            }
        }
    }

    func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        let id = photo.resolvedSettings.uniqueID
        let file = error == nil ? photo.fileDataRepresentation() : nil
        queue.async {
            guard self.active?.id == id else { return }
            self.active?.data = file
            self.active?.failure = error
        }
    }

    func photoOutput(_ output: AVCapturePhotoOutput, didFinishCaptureFor resolvedSettings: AVCaptureResolvedPhotoSettings, error: Error?) {
        let id = resolvedSettings.uniqueID
        queue.async {
            guard let request = self.active, request.id == id else { return }
            self.active = nil
            if let problem = error ?? request.failure {
                request.callback.resume(throwing: problem)
            } else if let file = request.data, !file.isEmpty {
                request.callback.resume(returning: Exposure(bytes: file, request: request.info, time: request.started))
            } else {
                request.callback.resume(throwing: CaptureIssue.message("没有收到完整的原片，编号未增加。"))
            }
            if self.stopAfterShot { self.stopAfterShot = false; self.session.stopRunning() }
        }
    }
}

// The guide has no reference to the photo output. It draws only inside the fitted preview.
final class FinderView: UIView {
    override class var layerClass: AnyClass { AVCaptureVideoPreviewLayer.self }
    var preview: AVCaptureVideoPreviewLayer { layer as! AVCaptureVideoPreviewLayer }
    let strokes = CAShapeLayer()
    var mark: Mark = .none { didSet { setNeedsLayout() } }
    override init(frame: CGRect) {
        super.init(frame: frame)
        isUserInteractionEnabled = false
        backgroundColor = .black
        preview.videoGravity = .resizeAspect
        strokes.fillColor = UIColor.clear.cgColor
        strokes.strokeColor = UIColor.white.withAlphaComponent(0.94).cgColor
        strokes.lineWidth = 2; strokes.lineCap = .round; strokes.lineJoin = .round
        strokes.shadowColor = UIColor.black.cgColor; strokes.shadowOpacity = 0.5
        strokes.shadowRadius = 2; strokes.shadowOffset = .zero
        layer.addSublayer(strokes)
    }
    required init?(coder: NSCoder) { fatalError("Programmatic view") }
    override func layoutSubviews() {
        super.layoutSubviews()
        let unit = CGRect(x: 0, y: 0, width: 1, height: 1)
        let rect = preview.layerRectConverted(fromMetadataOutputRect: unit).intersection(bounds)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        defer { CATransaction.commit() }
        strokes.frame = bounds
        guard rect.width > 60, rect.height > 60, !rect.isNull else { strokes.path = nil; return }
        let p = UIBezierPath()
        func pt(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: rect.minX + x * rect.width, y: rect.minY + y * rect.height) }
        func line(_ a: CGPoint, _ b: CGPoint, _ c: CGPoint) { p.move(to: a); p.addLine(to: b); p.addLine(to: c) }
        switch mark {
        case .corners:
            for x: CGFloat in [0.055, 0.945] {
                for y: CGFloat in [0.05, 0.95] {
                    line(pt(x + (x < 0.5 ? 0.078 : -0.078), y), pt(x,y), pt(x,y + (y < 0.5 ? 0.06 : -0.06)))
                }
            }
        case .arc:
            p.move(to: pt(0.66,0.9)); p.addQuadCurve(to: pt(0.92,0.84), controlPoint: pt(0.83,0.9))
            line(pt(0.88,0.84),pt(0.92,0.84),pt(0.91,0.876))
        case .up:
            line(pt(0.88,0.61),pt(0.88,0.38),pt(0.84,0.42)); p.move(to: pt(0.88,0.38)); p.addLine(to: pt(0.92,0.42))
        case .edge:
            line(pt(0.105,0.29),pt(0.07,0.29),pt(0.07,0.4)); line(pt(0.07,0.6),pt(0.07,0.71),pt(0.105,0.71))
        case .middle:
            line(pt(0.48,0.3),pt(0.5,0.3),pt(0.5,0.7)); p.addLine(to: pt(0.52,0.7))
        case .none: break
        }
        strokes.path = p.cgPath
    }
}

struct Finder: UIViewRepresentable {
    let session: AVCaptureSession
    let mark: Mark
    func makeUIView(context: Context) -> FinderView {
        let view = FinderView(frame: .zero)
        view.preview.session = session
        return view
    }
    func updateUIView(_ view: FinderView, context: Context) {
        if let connection = view.preview.connection, connection.isVideoRotationAngleSupported(90),
           connection.videoRotationAngle != 90 { connection.videoRotationAngle = 90 }
        view.mark = mark
    }
    static func dismantleUIView(_ view: FinderView, coordinator: ()) {
        view.preview.session = nil
    }
}

