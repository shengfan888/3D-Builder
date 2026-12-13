import Foundation
import ImageIO
import CryptoKit
import UniformTypeIdentifiers

// Only the index and access bookmarks live under Application Support.
// Originals stay visible in Files, even without a configured provider.
struct Disk {
    let shelf: URL
    let index: URL
    static let fm = FileManager.default

    init(shelf: URL, privateFolder: URL) throws {
        self.shelf = shelf
        index = privateFolder.appendingPathComponent("library.json")
        for folder in [shelf, privateFolder] {
            try Self.fm.createDirectory(at: folder, withIntermediateDirectories: true)
        }
    }

    static func phone() throws -> Disk {
        let docs = try fm.url(for: .documentDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        let support = try fm.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        return try Disk(shelf: docs.appendingPathComponent("照片", isDirectory: true),
                        privateFolder: support.appendingPathComponent("FrameKit", isDirectory: true))
    }

    func save(_ library: Library) throws {
        let data = try JSONEncoder().encode(library)
        try data.write(to: index, options: .atomic)
    }

    func load() throws -> Library {
        guard Self.fm.fileExists(atPath: index.path) else { return Library() }
        var library = try JSONDecoder().decode(Library.self, from: Data(contentsOf: index))
        guard library.rolls.filter({ $0.phase == .open }).count <= 1,
              library.rolls.allSatisfy({ $0.route.tips.indices.contains($0.step) && Self.leaf($0.base) }) else {
            throw CaptureIssue.message("记录无法核对。照片仍在「文件」App，请先备份。")
        }
        if let p = library.pending {
            guard let n = library.rolls.firstIndex(where: { $0.id == p.rollID }) else {
                throw CaptureIssue.message("有一张照片需要手工核对，请检查本机文件。")
            }
            let roll = library.rolls[n]
            let out = try original(roll, p.frame)
            if Self.fm.fileExists(atPath: out.path) {
                try Self.verify(out, p.frame)
                try library.rolls[n].append(p.frame)
            }
            library.pending = nil
            try save(library)
        }
        return library
    }

    static func leaf(_ name: String) -> Bool {
        !name.isEmpty && name != "." && name != ".." && !name.contains("/") && !name.contains("\\")
    }

    func groupURL(_ roll: Roll) -> URL {
        shelf.appendingPathComponent(roll.base, isDirectory: true)
    }

    func original(_ roll: Roll, _ frame: Frame) throws -> URL {
        guard Self.leaf(roll.base), Self.leaf(frame.name), frame.name.hasPrefix(roll.base + "_") else {
            throw CaptureIssue.message("文件名异常。")
        }
        return groupURL(roll).appendingPathComponent(frame.name)
    }

    func makeRoll(name: String, route: Route, library: Library, now: Date = Date()) throws -> Roll {
        guard library.active == nil else { throw CaptureIssue.message("请先结束当前组。") }
        let root = Naming.base(name: name, date: now)
        var base = root
        var i = 2
        while library.rolls.contains(where: { $0.base == base }) ||
                Self.fm.fileExists(atPath: shelf.appendingPathComponent(base).path) {
            base = "\(root)-\(i)"; i += 1
        }
        let visible = Naming.clean(name)
        return Roll(id: UUID(), title: visible.isEmpty ? now.formatted(date: .abbreviated, time: .shortened) : visible,
                    base: base, started: now, firstRoute: route, route: route, target: library.target)
    }

    static func hex<S: Sequence>(_ data: S) -> String where S.Element == UInt8 {
        data.map { String(format: "%02x", $0) }.joined()
    }

    static func verify(_ url: URL, _ frame: Frame) throws {
        let handle = try FileHandle(forReadingFrom: url)
        defer { try? handle.close() }
        var sum = SHA256()
        var size = 0
        while let chunk = try handle.read(upToCount: 1_048_576), !chunk.isEmpty {
            size += chunk.count
            sum.update(data: chunk)
        }
        guard frame.bytes == size, size > 0, hex(sum.finalize()) == frame.sha256 else {
            throw CaptureIssue.message("「\(frame.name)」的内容不一致，已停止写入。请核对原件或换目录。")
        }
    }

    static func inspect(_ data: Data, _ roll: Roll, info: CaptureInfo, time: Date) throws -> Frame {
        guard !data.isEmpty, let src = CGImageSourceCreateWithData(data as CFData, nil),
              CGImageSourceGetCount(src) > 0,
              let typeID = CGImageSourceGetType(src),
              let props = CGImageSourceCopyPropertiesAtIndex(src, 0, nil) as? [String: Any],
              let w = props[kCGImagePropertyPixelWidth as String] as? Int,
              let h = props[kCGImagePropertyPixelHeight as String] as? Int, w > 0, h > 0 else {
            throw CaptureIssue.message("没能读出原片尺寸，本次不计入。")
        }
        let exif = props[kCGImagePropertyExifDictionary as String] as? [String: Any]
        let iso = (exif?[kCGImagePropertyExifISOSpeedRatings as String] as? [NSNumber])?.first?.doubleValue
        let speed = (exif?[kCGImagePropertyExifExposureTime as String] as? NSNumber)?.doubleValue
        let orientation = props[kCGImagePropertyOrientation as String] as? Int
        let ext: String
        switch typeID as String {
        case UTType.heic.identifier: ext = "HEIC"
        case UTType.heif.identifier: ext = "HEIF"
        case UTType.jpeg.identifier: ext = "JPG"
        default: throw CaptureIssue.message("相机返回了未支持的照片格式，本次不计入。")
        }
        let name = Naming.name(base: roll.base, number: roll.count + 1, ext: ext)
        return Frame(name: name, number: roll.count + 1, time: time, route: roll.route, guideStep: roll.step,
                     guideVisible: roll.guideVisible, request: info, format: ext, width: w, height: h,
                     orientation: orientation, iso: iso, exposureSeconds: speed, bytes: data.count,
                     sha256: hex(SHA256.hash(data: data)))
    }

    // Reserve the name in the index before installing a verified file. Recovery replays only this reservation.
    func install(_ data: Data, roll: Roll, frame: Frame) throws {
        let folder = groupURL(roll)
        try Self.fm.createDirectory(at: folder, withIntermediateDirectories: true)
        let target = try original(roll, frame)
        let temp = index.deletingLastPathComponent().appendingPathComponent(UUID().uuidString + ".tmp")
        defer { try? Self.fm.removeItem(at: temp) }
        try data.write(to: temp, options: .withoutOverwriting)
        try Self.verify(temp, frame)
        try Self.fm.moveItem(at: temp, to: target)
        try Self.verify(target, frame)
    }

    func report(_ roll: Roll) throws -> URL {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let file = Self.fm.temporaryDirectory.appendingPathComponent(roll.base + "-核对.json")
        try encoder.encode(Report(roll)).write(to: file, options: .atomic)
        return file
    }
}

// File Provider access is scoped to a user-selected directory. A completed write is not a server receipt.
enum Delivery {
    static func remember(_ url: URL) throws -> TargetFolder {
        guard url.startAccessingSecurityScopedResource() else { throw CaptureIssue.message("无法访问该目录，请重新选择。") }
        defer { url.stopAccessingSecurityScopedResource() }
        let bookmark = try url.bookmarkData(options: .minimalBookmark, includingResourceValuesForKeys: nil, relativeTo: nil)
        return TargetFolder(name: url.lastPathComponent, bookmark: bookmark)
    }

    static func access<T>(_ folder: TargetFolder, _ operation: (URL) throws -> T) throws -> T {
        var stale = false
        let root = try URL(resolvingBookmarkData: folder.bookmark, bookmarkDataIsStale: &stale)
        guard !stale, root.startAccessingSecurityScopedResource() else {
            throw CaptureIssue.message("目录授权已失效，请重新选择文件夹。")
        }
        defer { root.stopAccessingSecurityScopedResource() }
        return try operation(root)
    }

    static func coordinated<T>(_ url: URL, _ body: @escaping (URL) throws -> T) throws -> T {
        let coordinator = NSFileCoordinator(filePresenter: nil)
        var error: NSError?
        var outcome: Result<T, Error>?
        coordinator.coordinate(writingItemAt: url, options: .forMerging, error: &error) { item in
            outcome = Result { try body(item) }
        }
        if let error { throw error }
        guard let outcome else { throw CaptureIssue.message("网盘目录暂不可用，请稍后重试。") }
        return try outcome.get()
    }

    static func choosePath(_ roll: Roll, root: URL) -> String {
        var path = roll.base
        var i = 2
        while Disk.fm.fileExists(atPath: root.appendingPathComponent(path).path) {
            path = "\(roll.base)-\(i)"; i += 1
        }
        return path
    }

    static func copy(_ disk: Disk, _ roll: Roll, _ frame: Frame, to root: URL) throws {
        guard let path = roll.destination, Disk.leaf(path) else { throw CaptureIssue.message("没有可用的目标目录。") }
        let source = try disk.original(roll, frame)
        try Disk.verify(source, frame)
        let folder = root.appendingPathComponent(path, isDirectory: true)
        try Disk.fm.createDirectory(at: folder, withIntermediateDirectories: true)
        let file = folder.appendingPathComponent(frame.name)
        if !Disk.fm.fileExists(atPath: file.path) {
            let staging = folder.appendingPathComponent("FrameKit-" + UUID().uuidString + ".part")
            defer { try? Disk.fm.removeItem(at: staging) }
            try Disk.fm.copyItem(at: source, to: staging)
            try Disk.verify(staging, frame)
            try Disk.fm.moveItem(at: staging, to: file)
        }
        try Disk.verify(file, frame)
    }
}

