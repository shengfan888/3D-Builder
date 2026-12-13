import SwiftUI
import UIKit
import UniformTypeIdentifiers

extension Color {
    static let fir = Color(red: 0.043, green: 0.349, blue: 0.314)
    static let linen = Color(red: 0.98, green: 0.973, blue: 0.953)
    static let darkFir = Color(red: 0.075, green: 0.184, blue: 0.165)
    static let pale = Color(red: 0.892, green: 0.94, blue: 0.91)
    static let oat = Color(red: 0.943, green: 0.927, blue: 0.89)
}

struct SolidButton: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.headline)
            .frame(maxWidth: .infinity, minHeight: 54)
            .foregroundStyle(.white).background(Color.fir, in: Capsule())
            .opacity(configuration.isPressed ? 0.78 : 1)
            .contentShape(Capsule())
    }
}

struct WarningDisplay: ViewModifier {
    @EnvironmentObject private var model: AppState
    func body(content: Content) -> some View {
        content.alert("请检查", isPresented: Binding(get: { model.warning != nil }, set: {
            if !$0 { model.warning = nil }
        })) {
            Button("知道了", role: .cancel) { model.warning = nil }
        } message: { Text(model.warning ?? "") }
    }
}

@main @MainActor
struct FrameKitApp: App {
    @StateObject private var model = AppState()
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            Home()
                .environmentObject(model)
                .tint(.fir)
                .preferredColorScheme(.light)
                .onAppear { model.load() }
                .onChange(of: phase) { _, latest in model.foreground(latest == .active) }
        }
    }
}

struct RoutePicker: View {
    var current: Route
    var during: Bool
    var choose: (Route, Int) -> Void
    var body: some View {
        Menu {
            ForEach(Route.allCases) { r in
                Button { choose(r, 0) } label: {
                    Label(r.title, systemImage: r == current ? "checkmark" : r.symbol)
                    Text(r.when)
                }
            }
            if during, let extra = current.extra {
                Divider()
                Button(extra.0, systemImage: "plus") { choose(current, extra.1) }
            }
        } label: {
            HStack(spacing: 7) {
                Image(systemName: current.symbol)
                Text(current.title).fontWeight(.semibold)
                Image(systemName: "chevron.down").font(.caption)
            }
            .frame(minHeight: 44).padding(.horizontal, 14)
            .background(Color.pale, in: Capsule()).foregroundStyle(Color.fir)
        }
    }
}

struct FolderAction: View {
    @EnvironmentObject private var model: AppState
    var id: UUID? = nil
    @State private var showFolder = false
    @State private var choices = false

    var body: some View {
        Button {
            if id == nil && model.library.target != nil { choices = true } else { showFolder = true }
        } label: {
            if id != nil {
                Label("为这组选文件夹", systemImage: "folder.badge.plus")
            } else {
                HStack(spacing: 8) {
                    Image(systemName: "folder")
                    if let target = model.library.target {
                        Text("结束后自动存入「\(target.name)」").lineLimit(1).truncationMode(.middle)
                    } else { Text("仅存本机 · 可选同步文件夹") }
                    Spacer()
                    Image(systemName: "chevron.right").font(.caption)
                }
                .font(.subheadline).foregroundStyle(Color.fir)
                .frame(minHeight: 46).contentShape(Rectangle())
            }
        }
        .confirmationDialog("以后每组拍完存到哪里？", isPresented: $choices, titleVisibility: .visible) {
            Button("换文件夹") { showFolder = true }
            Button("仅存本机") { model.setTarget(nil) }
            Button("取消", role: .cancel) {}
        }
        .fileImporter(isPresented: $showFolder, allowedContentTypes: [.folder]) { result in
            switch result {
            case .success(let url): model.setTarget(url, for: id)
            case .failure(let error): model.warning = error.localizedDescription
            }
        }
    }
}

struct Home: View {
    @EnvironmentObject private var model: AppState
    @State private var tutorial = false
    @State private var library = false
    @FocusState private var typing: Bool
    private var route: Route { model.active?.route ?? model.initialRoute }
    private var step: Int { model.active?.step ?? 0 }
    private var waiting: Int { model.library.rolls.filter { $0.phase == .blocked || $0.phase == .queued }.count }

    var body: some View {
        NavigationStack {
            GeometryReader { size in
                ScrollView {
                    VStack(spacing: 12) {
                        HStack {
                            if model.active == nil {
                                RoutePicker(current: route, during: false) { r, _ in model.initialRoute = r }
                            } else {
                                Label(route.title, systemImage: route.symbol).font(.headline)
                            }
                            Spacer()
                            Button { typing = false; tutorial = true } label: {
                                Label("拍法图解", systemImage: "play.circle").font(.subheadline.bold()).frame(minHeight: 44)
                            }
                        }
                        Example(route: route, step: step)
                            .frame(height: min(max(size.size.height - 372, 172), 395))
                            .onTapGesture { typing = false; tutorial = true }
                            .accessibilityLabel("三维拍摄示例")
                        VStack(spacing: 6) {
                            Text(route.tips[step].title).font(.title2.bold()).foregroundStyle(Color.darkFir)
                            Text(route.tips[step].note).font(.subheadline).foregroundStyle(.secondary)
                                .multilineTextAlignment(.center)
                        }.padding(.vertical, 4)
                        if let problem = model.loadIssue {
                            Text(problem).foregroundStyle(.red)
                        } else if let active = model.active {
                            HStack {
                                Text(active.title).font(.headline).lineLimit(1)
                                Spacer()
                                Text("已存 \(active.count) 张").foregroundStyle(.secondary)
                            }
                            Button("继续拍摄") { model.begin() }.buttonStyle(SolidButton())
                            Button(active.count == 0 ? "取消空组" : "结束这组") { model.finish() }
                                .frame(minHeight: 44)
                        } else {
                            VStack(spacing: 2) {
                                HStack(spacing: 16) {
                                    Text("组名").fontWeight(.semibold)
                                    TextField("留空按时间命名", text: $model.name)
                                        .focused($typing).submitLabel(.done).onSubmit { typing = false }
                                        .autocorrectionDisabled()
                                }
                                .padding(.horizontal, 16).frame(minHeight: 52)
                                .background(.white, in: RoundedRectangle(cornerRadius: 16))
                                .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.fir.opacity(typing ? 0.95 : 0.23)))
                                if !model.name.isEmpty && model.name != Naming.clean(model.name) {
                                    Text(Naming.clean(model.name).isEmpty ? "按时间命名" : "文件名前缀　\(Naming.clean(model.name))")
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                                FolderAction().padding(.horizontal, 4)
                            }
                            Button { typing = false; model.begin() } label: {
                                Label("开始拍摄", systemImage: "camera")
                            }.buttonStyle(SolidButton())
                        }
                        if waiting > 0 {
                            Button("\(waiting) 组正在写入或需要重试") { library = true }
                                .font(.subheadline).frame(minHeight: 44)
                        }
                    }.padding(.horizontal, 18).padding(.bottom, 15)
                }
                .scrollDismissesKeyboard(.interactively)
            }
            .background(Color.linen.ignoresSafeArea())
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Label("取景助手", systemImage: "viewfinder.circle").labelStyle(.titleAndIcon)
                        .font(.headline).foregroundStyle(Color.darkFir)
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button { library = true } label: {
                        Label("照片组", systemImage: "photo.stack").labelStyle(.titleAndIcon)
                    }
                }
            }
        }
        .modifier(WarningDisplay())
        .sheet(isPresented: $tutorial) { Tutorial(route: route, start: step) }
        .sheet(isPresented: $library) { History() }
        .sheet(item: $model.receipt) { group in
            NavigationStack { Receipt(id: group.id, justFinished: true) }
                .presentationDetents([.medium, .large]).presentationDragIndicator(.visible)
                .modifier(WarningDisplay())
        }
        .fullScreenCover(isPresented: $model.inCamera, onDismiss: { model.didLeaveCamera() }) { ShootView() }
    }
}

struct Example: View {
    let route: Route
    let step: Int
    var map = false
    var body: some View {
        let file = route.prefix + String(step) + (map ? "-map" : "")
        let ext = map ? "png" : "jpg"
        if let url = Bundle.main.url(forResource: file, withExtension: ext, subdirectory: "Examples"),
           let ui = UIImage(contentsOfFile: url.path) {
            Image(uiImage: ui).resizable().scaledToFit()
                .background(Color.oat)
                .clipShape(RoundedRectangle(cornerRadius: map ? 16 : 22))
        } else {
            Label("图示未载入", systemImage: "photo").foregroundStyle(.secondary)
        }
    }
}

struct Tutorial: View {
    @Environment(\.dismiss) private var dismiss
    let route: Route
    @State private var index: Int
    init(route: Route, start: Int) { self.route = route; _index = State(initialValue: start) }
    var body: some View {
        let tip = route.tips[index]
        NavigationStack {
            ScrollView {
                VStack(spacing: 14) {
                    Example(route: route, step: index).frame(maxHeight: 330)
                    Text(tip.title).font(.title2.bold())
                    Text(tip.note).foregroundStyle(.secondary).multilineTextAlignment(.center)
                    Example(route: route, step: index, map: true).frame(maxHeight: 178)
                    Text("实色手机是下一步。只看走位，不计入照片张数。")
                        .font(.footnote).foregroundStyle(.secondary)
                }.padding()
            }
            .safeAreaInset(edge: .bottom) {
                HStack {
                    Button("上一步") { index -= 1 }.disabled(index == 0).frame(minWidth: 70, minHeight: 44)
                    Spacer()
                    Text("\(index + 1) / \(route.tips.count)").monospacedDigit().foregroundStyle(.secondary)
                    Spacer()
                    Button(index == route.tips.count - 1 ? "返回" : "下一步") {
                        if index == route.tips.count - 1 { dismiss() } else { index += 1 }
                    }.frame(minWidth: 70, minHeight: 44)
                }.padding(.horizontal, 20).background(Color.linen)
            }
            .background(Color.linen.ignoresSafeArea())
            .navigationTitle(route.title + " · 走位示意").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("完成") { dismiss() } } }
        }
    }
}

