import Foundation

enum CaptureIssue: LocalizedError {
    case message(String)
    var errorDescription: String? {
        switch self { case .message(let text): return text }
    }
}

enum Route: String, CaseIterable, Codable, Identifiable {
    case around, along, inside, detail
    var id: String { rawValue }
    var title: String {
        switch self {
        case .around: return "绕着拍"
        case .along: return "沿着拍"
        case .inside: return "拍空间"
        case .detail: return "拍细节"
        }
    }
    var symbol: String {
        switch self {
        case .around: return "arrow.triangle.2.circlepath"
        case .along: return "arrow.left.and.right"
        case .inside: return "square.split.2x1"
        case .detail: return "viewfinder"
        }
    }
    var when: String {
        switch self {
        case .around: return "东西不动，人能走到几面"
        case .along: return "只能拍一面，或太长、太大拍不全"
        case .inside: return "人在里面，要看清几处怎么连起来"
        case .detail: return "补拍局部，留住周围的位置"
        }
    }
    var prefix: String {
        switch self {
        case .around: return "arch"
        case .along: return "line"
        case .inside: return "space"
        case .detail: return "near"
        }
    }
    var tips: [Tip] {
        switch self {
        case .around: return [
            Tip("先把整体拍全", "四周留一点空，最外沿也拍进来。", .corners),
            Tip("往旁边绕一小步", "东西不动，镜头继续对着同一处。", .arc),
            Tip("再绕一小步", "保留刚才的一部分，也拍到新的侧面。", .arc),
            Tip("继续绕，别跳过一面", "需要看上面时，点拍法选「补拍高处」。", .arc),
            Tip("抬高手机，向下看", "先拍到刚才那一面，再挪高一点。", .up),
            Tip("保持高度继续绕", "带上刚才那条边，看看有没有新露出来的地方。", .arc)
        ]
        case .along: return [
            Tip("从一端开始拍", "选一处好认的边角，把起点留在画面里。", .edge),
            Tip("平移一小步", "朝向先不变，保留上一张的一部分。", .edge),
            Tip("保持距离接着拍", "上张右边的花纹，这张左边也要有。", .edge),
            Tip("向旁边走，别跳段", "遇到重复花纹，拍进旁边好认的边角。", .edge),
            Tip("一直拍到另一端", "看不出怎么接的地方，回去补一张。", .edge),
            Tip("把另一端也拍进来", "太高就分上下两排，两排也要有重叠。", .corners)
        ]
        case .inside: return [
            Tip("先找好认的起点", "拍下它和周围的位置关系。", .corners),
            Tip("换个位置，站稳再拍", "先看路，再找上一张里好认的地方。", .none),
            Tip("留住刚才那一面", "往前一点，把新看到的地方也拍进来。", .none),
            Tip("遇到转角，带上两边", "门口也一样，拍清两边怎么接。", .middle),
            Tip("接着拍新的一面", "保留一点刚才经过的地方。", .none),
            Tip("沿下一面继续走", "站稳再拍，遇到转角带上两边。", .none)
        ]
        case .detail: return [
            Tip("先交代它在哪儿", "先从稍远的地方拍，让人找得到这一处。", .corners),
            Tip("靠近一点，带上周围", "留一圈好认的边缘，先别贴得太近。", .corners),
            Tip("停稳，拍清这处细节", "模糊就退一点。想看起伏可从斜侧补拍。", .none),
            Tip("从斜侧再拍一张", "让同一处留在画面里，只拍平面时可省略。", .none)
        ]
        }
    }
    func after(_ index: Int) -> Int {
        switch self {
        case .around: return min(index + 1, index >= 4 ? 5 : 3)
        case .along: return min(index + 1, 4)
        case .inside: return min(index + 1, 5)
        case .detail: return min(index + 1, index >= 3 ? 3 : 2)
        }
    }
    var extra: (String, Int)? {
        switch self {
        case .around: return ("补拍高处", 4)
        case .detail: return ("从斜侧补拍", 3)
        default: return nil
        }
    }
}

enum Mark { case corners, arc, edge, up, middle, none }
struct Tip {
    var title: String
    var note: String
    var mark: Mark
    init(_ title: String, _ note: String, _ mark: Mark) {
        self.title = title; self.note = note; self.mark = mark
    }
}

enum Naming {
    static func clean(_ input: String) -> String {
        let blocked = CharacterSet(charactersIn: "/\\:<>?\"*|._\u{202a}\u{202b}\u{202c}\u{202d}\u{202e}\u{2066}\u{2067}\u{2068}\u{2069}")
            .union(.whitespacesAndNewlines).union(.controlCharacters)
        let parts = input.precomposedStringWithCanonicalMapping.components(separatedBy: blocked).filter { !$0.isEmpty }
        var output = ""
        for symbol in parts.joined(separator: "_").prefix(28) {
            let next = String(symbol)
            if output.utf8.count + next.utf8.count > 88 { break }
            output.append(symbol)
        }
        return output.trimmingCharacters(in: CharacterSet(charactersIn: "_"))
    }

    static func base(name: String, date: Date, timeZone: TimeZone = .current) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.calendar = Calendar(identifier: .gregorian)
        f.timeZone = timeZone
        f.dateFormat = "yyyyMMdd_HHmmss"
        let cleanName = clean(name)
        return (cleanName.isEmpty ? "" : cleanName + "_") + f.string(from: date)
    }

    static func name(base: String, number: Int, ext: String) -> String {
        base + "_" + String(format: "%03d", number) + "." + ext
    }
}

struct TargetFolder: Codable {
    let name: String
    let bookmark: Data
}
struct CaptureInfo: Codable {
    let lens: String
    let requestedSize: String
    let requestedCodec: String
    let rotation: Double
    let quality: String
}
struct Frame: Codable, Identifiable {
    var id: String { name }
    let name: String
    let number: Int
    let time: Date
    let route: Route
    let guideStep: Int
    let guideVisible: Bool
    let request: CaptureInfo
    let format: String
    let width: Int
    let height: Int
    let orientation: Int?
    let iso: Double?
    let exposureSeconds: Double?
    let bytes: Int
    let sha256: String
    var dimensions: String { "\(width) × \(height)" }
    var short: String { "\(format)  ·  \(dimensions)" }
    var matchesRequestedSize: Bool { "\(max(width,height))×\(min(width,height))" == request.requestedSize }
}

enum Phase: String, Codable {
    case open, local, queued, sent, blocked
    var label: String {
        switch self {
        case .open: return "拍摄中"
        case .local: return "已存本机"
        case .queued: return "待写入"
        case .sent: return "已写入文件夹"
        case .blocked: return "待重试"
        }
    }
}

struct Roll: Identifiable, Codable {
    let id: UUID
    let title: String
    let base: String
    let started: Date
    let firstRoute: Route
    var route: Route
    var target: TargetFolder?
    var destination: String?
    var step = 0
    var guideVisible = true
    var phase: Phase = .open
    var frames: [Frame] = []
    var problem: String?
    var count: Int { frames.count }
    var tip: Tip { route.tips[step] }

    mutating func change(_ newRoute: Route, at newStep: Int = 0) {
        guard phase == .open, newRoute.tips.indices.contains(newStep) else { return }
        route = newRoute
        step = newStep
    }
    mutating func append(_ frame: Frame) throws {
        guard phase == .open, frame.number == count + 1, frame.route == route, frame.guideStep == step else {
            throw CaptureIssue.message("拍摄记录发生变化，请先核对本机照片。")
        }
        frames.append(frame)
        step = route.after(step)
    }
    mutating func finish() {
        guard phase == .open, count > 0 else { return }
        phase = target == nil ? .local : .queued
    }
}
struct PendingFrame: Codable {
    let rollID: UUID
    let frame: Frame
}
struct Library: Codable {
    var target: TargetFolder?
    var rolls: [Roll] = []
    var pending: PendingFrame?
    var active: Roll? { rolls.first { $0.phase == .open } }
}

struct Report: Encodable {
    let schema = "FrameKit-1"
    let group: String
    let created: Date
    let status: String
    let deliveredFolder: String?
    let frames: [Frame]
    init(_ roll: Roll) {
        group = roll.base; created = roll.started
        status = roll.phase.label
        deliveredFolder = roll.phase == .sent ? roll.destination : nil
        frames = roll.frames
    }
}

