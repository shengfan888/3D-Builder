import Foundation
import CryptoKit
import ImageIO

@main
enum PhotoTest {
    static func main() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("FrameKit-check-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let disk = try Disk(shelf: root.appendingPathComponent("originals"), privateFolder: root.appendingPathComponent("index"))
        let remote = root.appendingPathComponent("folder")
        try FileManager.default.createDirectory(at: remote, withIntermediateDirectories: true)
        let path = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let a = try Data(contentsOf: path.appendingPathComponent("arch0.jpg"))
        let b = try Data(contentsOf: path.appendingPathComponent("arch1.jpg"))
        let info = CaptureInfo(lens: "fixture", requestedSize: "898×820", requestedCodec: "JPG", rotation: 90, quality: "quality")
        var state = try disk.load()
        let now = Date(timeIntervalSince1970: 1797000000)
        var roll = try disk.makeRoll(name: " .. /摆件:* 01", route: .around, library: state, now: now)
        precondition(roll.title == "摆件_01")
        state.rolls = [roll]
        try disk.save(state)
        precondition(state.active?.count == 0)
        let first = try Disk.inspect(a, roll, info: info, time: now)
        precondition(first.name.hasSuffix("_001.JPG") && first.width == 820 && first.height == 898)
        state.pending = PendingFrame(rollID: roll.id, frame: first)
        try disk.save(state)
        state = try disk.load() // interruption before original file is durable
        precondition(state.pending == nil && state.active?.count == 0)
        state.pending = PendingFrame(rollID: roll.id, frame: first)
        try disk.save(state)
        try disk.install(a, roll: roll, frame: first)
        state = try disk.load() // interruption after move, before index commit
        precondition(state.active?.count == 1 && state.pending == nil)
        roll = state.rolls[0]
        roll.change(.detail)
        roll.guideVisible = false
        let second = try Disk.inspect(b, roll, info: info, time: now)
        precondition(second.name.hasSuffix("_002.JPG") && !second.guideVisible)
        try disk.install(b, roll: roll, frame: second)
        try roll.append(second)
        do {
            try roll.append(second)
            preconditionFailure("Duplicate callback accepted")
        } catch {}
        do {
            _ = try Disk.inspect(Data(), roll, info: info, time: now)
            preconditionFailure("Empty file accepted")
        } catch {}
        roll.finish()
        precondition(roll.phase == .local)
        state.rolls = [roll]
        let next = try disk.makeRoll(name: roll.title, route: .along, library: state, now: now)
        precondition(next.base == roll.base + "-2")
        try FileManager.default.createDirectory(at: remote.appendingPathComponent(roll.base), withIntermediateDirectories: true)
        roll.destination = Delivery.choosePath(roll, root: remote)
        precondition(roll.destination == roll.base + "-2")
        try Delivery.copy(disk, roll, first, to: remote)
        try Delivery.copy(disk, roll, first, to: remote)
        try Delivery.copy(disk, roll, second, to: remote)
        let folder = remote.appendingPathComponent(roll.destination!)
        let names = try FileManager.default.contentsOfDirectory(atPath: folder.path)
        precondition(Set(names) == Set([first.name,second.name]))
        let same = folder.appendingPathComponent(second.name)
        var corrupt = b
        corrupt[0] ^= 1
        try corrupt.write(to: same)
        do {
            try Delivery.copy(disk, roll, second, to: remote)
            preconditionFailure("Wrong bytes accepted")
        } catch {}
        let untouched = try Data(contentsOf: same)
        precondition(untouched == corrupt)
        let json = try JSONEncoder().encode(Report(roll))
        let text = String(decoding: json, as: UTF8.self)
        precondition(text.contains(first.sha256) && !text.contains("bookmark"))
        print("PASS  归组、连续编号、两种中断恢复、重复回调、空文件、复制、重试、同大小冲突和报告")
    }
}

