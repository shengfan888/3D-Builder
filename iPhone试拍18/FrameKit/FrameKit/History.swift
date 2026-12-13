import SwiftUI
import QuickLook

struct History: View {
    @EnvironmentObject var model: AppState
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack {
            List {
                if model.library.rolls.isEmpty {
                    Text("拍完后整组留在这里，原片也能在「文件」里找到。")
                }
                ForEach(model.library.rolls) { group in
                    NavigationLink {
                        Receipt(id: group.id, justFinished: false)
                    } label: {
                        HStack(spacing: 12) {
                            Image(systemName: "photo.stack").foregroundStyle(Color.fir)
                            VStack(alignment: .leading, spacing: 5) {
                                Text(group.title).font(.headline).lineLimit(1)
                                Text(group.started.formatted(date: .abbreviated, time: .shortened))
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                            Spacer()
                            VStack(alignment: .trailing) {
                                Text("\(group.count) 张")
                                Text(group.id == model.writing ? "写入中" : group.phase.label)
                                    .font(.caption).foregroundStyle(group.phase == .blocked ? Color.orange : Color.fir)
                            }
                        }.padding(.vertical, 5)
                    }
                }
                Section("在「文件」中查看原片") {
                    Text("我的 iPhone → 取景助手 → 照片\n尽量用复制，移走或改名会让本机记录找不到原件。卸载前请先在别处核对备份。")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }
            .navigationTitle("照片组").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("完成") { dismiss() } } }
        }.modifier(WarningDisplay())
    }
}

struct Receipt: View {
    @EnvironmentObject private var model: AppState
    @Environment(\.dismiss) private var dismiss
    let id: UUID
    let justFinished: Bool
    @State private var preview: URL?
    @State private var reportURL: URL?
    @State private var reportIssue: String?
    @State private var recheck: String?
    @State private var checking = false
    private var writing: Bool { id == model.writing }

    var body: some View {
        Group {
            if let group = model.roll(id) {
                List {
                    Section {
                        HStack {
                            Image(systemName: group.phase == .blocked ? "exclamationmark.circle" : "photo.stack")
                                .font(.title3).foregroundStyle(Color.fir)
                            Text(group.title).font(.headline).lineLimit(1)
                            Spacer()
                            Text("\(group.count) 张").monospacedDigit()
                        }
                        status(group)
                        if group.phase == .blocked && !writing {
                            Button("继续写入") { model.retry(id) }
                        }
                        if group.phase == .local || group.phase == .blocked { FolderAction(id: id) }
                        if justFinished {
                            Button("拍下一组") { dismiss() }.buttonStyle(SolidButton())
                                .listRowBackground(Color.clear).listRowInsets(EdgeInsets(top: 8, leading: 0, bottom: 2, trailing: 0))
                        }
                    }
                    if let last = group.frames.last {
                        Section("原片核对") {
                            LabeledContent("最近一张", value: last.short)
                            LabeledContent("请求上限", value: last.request.requestedSize)
                            LabeledContent("与请求尺寸不同", value: "\(group.frames.filter { !$0.matchesRequestedSize }.count) 张")
                            LabeledContent("本机目录", value: group.base).font(.footnote)
                            Button(checking ? "正在核对…" : "重新校验本机原片") { check(group) }
                                .disabled(checking)
                            if let recheck { Text(recheck).font(.footnote) }
                            if group.phase != .open {
                                if let reportURL {
                                    ShareLink(item: reportURL) { Label("分享核对记录", systemImage: "square.and.arrow.up") }
                                }
                                if let reportIssue { Text(reportIssue).font(.footnote) }
                                Text("记录含组名、拍摄时间、尺寸和文件摘要，不含照片或目录授权。可在 Mac 上核对网盘下载的原件。")
                                    .font(.footnote).foregroundStyle(.secondary)
                            }
                        }
                        Section("点照片查看原文件") {
                            ForEach(group.frames) { frame in
                                if let disk = model.disk, let url = try? disk.original(group, frame) {
                                    Button { preview = url } label: {
                                        VStack(alignment: .leading, spacing: 6) {
                                            Text(frame.name).lineLimit(1).truncationMode(.middle)
                                            Text("\(frame.short) · \(frame.guideVisible ? "引导开" : "引导关") · \(frame.route.title)")
                                                .font(.caption).foregroundStyle(.secondary)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                .navigationTitle(writing ? "写入中" : group.phase.label)
                .navigationBarTitleDisplayMode(.inline)
                .task(id: group.phase.rawValue) {
                    reportURL = nil; reportIssue = nil
                    if group.phase != .open, let disk = model.disk {
                        do { reportURL = try disk.report(group) }
                        catch { reportIssue = error.localizedDescription }
                    }
                }
            }
        }
        .quickLookPreview($preview)
    }

    @ViewBuilder private func status(_ group: Roll) -> some View {
        if writing {
            ProgressView("已核对 \(model.written) / \(group.count) 张", value: Double(model.written), total: Double(max(1,group.count)))
        } else {
            switch group.phase {
            case .open: Text("拍摄还没结束。回到首页可以继续。")
            case .local: Text("原片保存在本机。选择文件夹可以整组写入。")
            case .queued: Text("本机已保存，回到前台继续写入。")
            case .blocked:
                Text("本机照片已保留。\n" + (group.problem ?? "请检查同步目录。")).font(.subheadline)
            case .sent:
                Text("已写入「\(group.target?.name ?? "")」并逐张核对。云端同步请在网盘查看。").font(.subheadline)
                if let folder = group.destination { Text(folder).font(.caption).textSelection(.enabled) }
            }
        }
    }

    private func check(_ group: Roll) {
        guard let disk = model.disk else { return }
        checking = true; recheck = nil
        Task {
            defer { checking = false }
            do {
                try await Task.detached(priority: .utility) {
                    for photo in group.frames { try Disk.verify(disk.original(group, photo), photo) }
                }.value
                recheck = "\(group.count) 张均与拍摄时的文件一致。"
            } catch { recheck = error.localizedDescription }
        }
    }
}

