import SwiftUI
@preconcurrency import AVFoundation

@MainActor
final class AppState: ObservableObject {
    let camera = Camera()
    var disk: Disk?
    @Published private(set) var library = Library()
    @Published var name = ""
    @Published var initialRoute = Route.around
    @Published var inCamera = false
    @Published var cameraInfo: CaptureInfo?
    @Published var cameraIssue: String?
    @Published var warning: String?
    @Published var receipt: Roll?
    @Published private(set) var taking = false
    @Published private(set) var writing: UUID?
    @Published private(set) var written = 0
    @Published private(set) var loadIssue: String?
    @Published var standardSize = false
    private var generation = 0
    private var inForeground = true
    private var opened = false
    var active: Roll? { library.active }
    var localURL: URL? { disk?.shelf }
    var canCapture: Bool { cameraInfo != nil && !taking && active != nil && loadIssue == nil && inForeground }

    func load() {
        if opened { return }
        do {
            let storage = try Disk.phone()
            disk = storage
            library = try storage.load()
            initialRoute = active?.firstRoute ?? library.rolls.first?.firstRoute ?? .around
            opened = true
            pump()
        } catch { loadIssue = error.localizedDescription }
    }

    private func commit(_ changes: (inout Library) throws -> Void) throws {
        guard let disk, loadIssue == nil else { throw CaptureIssue.message("本机记录不可写，请先备份。") }
        var next = library
        try changes(&next)
        try disk.save(next)
        library = next
    }

    private func change(_ id: UUID, _ edit: (inout Roll) throws -> Void) throws {
        try commit { lib in
            guard let i = lib.rolls.firstIndex(where: { $0.id == id }) else {
                throw CaptureIssue.message("找不到这一组。")
            }
            try edit(&lib.rolls[i])
        }
    }

    func setTarget(_ url: URL?, for id: UUID? = nil) {
        do {
            let chosen = try url.map { try Delivery.remember($0) }
            if let id {
                guard id != writing, let chosen else { return }
                try change(id) { group in
                    guard group.phase != .open else { return }
                    group.target = chosen; group.destination = nil
                    group.phase = .queued; group.problem = nil
                }
                pump()
            } else {
                try commit { lib in
                    lib.target = chosen
                    if let i = lib.rolls.firstIndex(where: { $0.phase == .open }) { lib.rolls[i].target = chosen }
                }
            }
        } catch { warning = error.localizedDescription }
    }

    func begin() {
        guard let disk, !taking, loadIssue == nil else { return }
        if active == nil {
            do {
                let group = try disk.makeRoll(name: name, route: initialRoute, library: library)
                try commit { $0.rolls.insert(group, at: 0) }
                name = ""
            } catch { warning = error.localizedDescription; return }
        }
        inCamera = true
    }

    func foreground(_ isActive: Bool) {
        inForeground = isActive
        if !isActive { pauseCamera() }
        else {
            if inCamera { activateCamera() }
            pump()
        }
    }

    func pauseCamera() {
        generation += 1; cameraInfo = nil; camera.stop()
    }

    func activateCamera() {
        guard inCamera, inForeground else { return }
        generation += 1
        let ticket = generation
        cameraInfo = nil; cameraIssue = nil
        Task {
            let status = AVCaptureDevice.authorizationStatus(for: .video)
            var allowed = status == .authorized
            if status == .notDetermined { allowed = await AVCaptureDevice.requestAccess(for: .video) }
            guard ticket == generation, inCamera, inForeground else { return }
            guard allowed else { cameraIssue = "请在系统设置中允许「取景助手」使用相机。"; return }
            do {
                let info = try await camera.start(standard: standardSize)
                guard ticket == generation, inCamera else { return }
                cameraInfo = info
            } catch {
                if ticket == generation { cameraIssue = error.localizedDescription }
            }
        }
    }

    func sessionStopped() {
        guard inCamera, inForeground else { return }
        generation += 1
        cameraInfo = nil
        cameraIssue = "相机暂时中断，本组已保留。"
    }

    func setStandard(_ useStandard: Bool) {
        guard !taking else { return }
        standardSize = useStandard
        pauseCamera()
        activateCamera()
    }

    func changeGuide(_ route: Route, _ step: Int = 0) {
        guard let active, !taking else { return }
        do { try change(active.id) { $0.change(route, at: step) } }
        catch { warning = error.localizedDescription }
    }

    func toggleGuide() {
        guard let active, !taking else { return }
        do { try change(active.id) { $0.guideVisible.toggle() } }
        catch { warning = error.localizedDescription }
    }

    func snap() {
        guard canCapture, let group = active, let disk else { return }
        taking = true
        Task {
            defer { taking = false }
            do {
                let photo = try await camera.take()
                let frame = try await Task.detached(priority: .userInitiated) {
                    try Disk.inspect(photo.bytes, group, info: photo.request, time: photo.time)
                }.value
                guard active?.id == group.id, active?.count == group.count else {
                    throw CaptureIssue.message("当前照片组已变化。")
                }
                try commit { $0.pending = PendingFrame(rollID: group.id, frame: frame) }
                try await Task.detached(priority: .userInitiated) {
                    try disk.install(photo.bytes, roll: group, frame: frame)
                }.value
                try commit { lib in
                    guard let i = lib.rolls.firstIndex(where: { $0.id == group.id }) else {
                        throw CaptureIssue.message("当前照片组无法恢复。")
                    }
                    try lib.rolls[i].append(frame)
                    lib.pending = nil
                }
            } catch {
                let failed = error
                if library.pending != nil {
                    do {
                        library = try disk.load()
                        if active?.count == group.count + 1 { return }
                    } catch {
                        loadIssue = "无法确认最后一张。请先检查「文件」中的原片，再重新打开应用。"
                        pauseCamera(); inCamera = false
                        return
                    }
                }
                warning = "这张没存下，编号未增加。\n" + failed.localizedDescription
            }
        }
    }

    func finish() {
        guard let group = active, !taking else { return }
        do {
            if group.frames.isEmpty {
                try commit { $0.rolls.removeAll(where: { $0.id == group.id }) }
            } else {
                try change(group.id) { $0.finish() }
            }
            initialRoute = group.firstRoute
            standardSize = false
            pauseCamera()
            let wasInCamera = inCamera
            inCamera = false
            if group.count > 0, !wasInCamera { receipt = roll(group.id) }
            if group.count > 0, wasInCamera { recentlyFinished = group.id }
            pump()
        } catch { warning = error.localizedDescription }
    }

    private var recentlyFinished: UUID?
    func didLeaveCamera() {
        pauseCamera()
        if let id = recentlyFinished { recentlyFinished = nil; receipt = roll(id) }
    }

    func roll(_ id: UUID) -> Roll? { library.rolls.first { $0.id == id } }

    func retry(_ id: UUID) {
        guard writing != id, roll(id)?.phase == .blocked else { return }
        do {
            try change(id) { $0.phase = .queued; $0.problem = nil }
            pump()
        } catch { warning = error.localizedDescription }
    }

    // Run on file queues only. A new group may start without waiting for a prior delivery.
    private func pump() {
        guard inForeground, writing == nil, let disk, loadIssue == nil,
              let group = library.rolls.first(where: { $0.phase == .queued }),
              let destination = group.target else { return }
        writing = group.id; written = 0
        Task {
            defer {
                writing = nil; written = 0
                if inForeground && roll(group.id)?.phase != .queued { pump() }
            }
            do {
                var package = group
                if package.destination == nil {
                    let path = try await Task.detached(priority: .utility) {
                        try Delivery.access(destination) { url in
                            try Delivery.coordinated(url) { root in Delivery.choosePath(group, root: root) }
                        }
                    }.value
                    try change(group.id) { $0.destination = path }
                    package.destination = path
                }
                let closed = package
                for frame in closed.frames {
                    if !inForeground { return }
                    try await Task.detached(priority: .utility) {
                        try Delivery.access(destination) { url in
                            try Delivery.coordinated(url) { root in try Delivery.copy(disk, closed, frame, to: root) }
                        }
                    }.value
                    written += 1
                }
                try change(group.id) { $0.phase = .sent; $0.problem = nil }
            } catch {
                let message = error.localizedDescription
                do {
                    try change(group.id) { $0.phase = .blocked; $0.problem = message }
                } catch { warning = "目录写入已暂停，原片仍在本机。请重新打开应用。" }
            }
        }
    }
}

