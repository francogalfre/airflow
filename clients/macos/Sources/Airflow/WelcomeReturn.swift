import AppKit

/// One of the four permissions the guide follows.
enum GuidePermission: CaseIterable {
    case microphone, accessibility, inputMonitoring, screenRecording

    /// Whether System Settings can ask to quit and open the app again right after its switch is turned on.
    var isFollowedByQuestion: Bool { self != .accessibility }
}

/// The app that has just come to the front.
struct FrontApp {
    static let settingsIdentifier = "com.apple.systempreferences"
    let bundleIdentifier: String?
    /// False for the agents that draw the questions of macOS.
    let isOrdinary: Bool

    var isSettings: Bool { bundleIdentifier == Self.settingsIdentifier }
}

/// Decides when the welcome window comes back in front without covering what the person has to press.
@MainActor final class WelcomeReturn {
    private let isGivingPermissions: () -> Bool
    private let bringBack: () -> Void
    private var isSettingsInFront = false
    private var isReturnPending = false

    init(isGivingPermissions: @escaping () -> Bool, bringBack: @escaping () -> Void) {
        self.isGivingPermissions = isGivingPermissions
        self.bringBack = bringBack
    }

    /// The window just opened over this app.
    func begin(over app: FrontApp?) {
        isSettingsInFront = app?.isSettings ?? false
        isReturnPending = false
    }

    /// A question of macOS over System Settings does not count as leaving it.
    func activated(_ app: FrontApp) {
        guard app.isOrdinary else { return }

        let hasLeftSettings = isSettingsInFront && !app.isSettings
        isSettingsInFront = app.isSettings
        guard hasLeftSettings, isReturnPending || isGivingPermissions() else { return }

        isReturnPending = false
        bringBack()
    }

    /// While System Settings may be asking to quit and reopen, the window waits until the person leaves it.
    func granted(_ permissions: Set<GuidePermission>) {
        guard !permissions.isEmpty else { return }
        guard !isSettingsInFront || !permissions.contains(where: \.isFollowedByQuestion) else {
            isReturnPending = true
            return
        }

        bringBack()
    }
}

/// What a window needs to come back in front.
@MainActor protocol ReturningWindow: AnyObject {
    var isMiniaturized: Bool { get }
    func deminiaturize(_ sender: Any?)
    func orderFrontRegardless()
}

extension NSWindow: ReturningWindow {}

/// Since macOS 14 the system can ignore an app in the background that activates itself. Ordering the window needs no
/// activation, so it always works, and it leaves the keyboard and the window level as they were.
@MainActor func bringForward(_ window: any ReturningWindow) {
    if window.isMiniaturized { window.deminiaturize(nil) }
    window.orderFrontRegardless()
}

/// Knows which app is in front while it lives.
@MainActor protocol FrontAppSource: AnyObject {
    var current: FrontApp? { get }
}

/// Tells which app comes to the front.
@MainActor final class FrontAppObserver: NSObject, FrontAppSource {
    private let changed: (FrontApp) -> Void

    init(changed: @escaping (FrontApp) -> Void) {
        self.changed = changed
        super.init()
        NSWorkspace.shared.notificationCenter.addObserver(
            self, selector: #selector(activated), name: NSWorkspace.didActivateApplicationNotification, object: nil)
    }

    var current: FrontApp? { NSWorkspace.shared.frontmostApplication.map(FrontApp.init) }

    @objc private func activated(_ notification: Notification) {
        guard let app = notification.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication else { return }

        changed(FrontApp(app))
    }
}

private extension FrontApp {
    init(_ app: NSRunningApplication) {
        self.init(bundleIdentifier: app.bundleIdentifier, isOrdinary: app.activationPolicy == .regular)
    }
}
