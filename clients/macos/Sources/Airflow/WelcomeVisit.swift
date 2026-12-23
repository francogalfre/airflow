import AirflowUI

/// One stay of the person in the guide: its progress is kept and its window comes back until they leave.
@MainActor final class WelcomeVisit {
    typealias WatchFrontApp = (@escaping (FrontApp) -> Void) -> any FrontAppSource

    private let guide: Guide
    private let record: WelcomeRecord
    private let welcomeReturn: WelcomeReturn
    private let watchFrontApp: WatchFrontApp
    private var frontApps: (any FrontAppSource)?
    private(set) var isInterrupted = false

    init(guide: Guide, record: WelcomeRecord, permissions: Permissions, watchFrontApp: @escaping WatchFrontApp,
         bringBack: @escaping () -> Void) {
        self.guide = guide
        self.record = record
        self.watchFrontApp = watchFrontApp
        welcomeReturn = WelcomeReturn(
            isGivingPermissions: { guide.isGivingPermissions }, bringBack: { if guide.visible { bringBack() } })
        permissions.granted = { [welcomeReturn] in welcomeReturn.granted($0) }
    }

    func begin() {
        guide.keepProgress = record.keep
        record.begin(guide)
        guide.visible = true
        let source = watchFrontApp { [welcomeReturn] in welcomeReturn.activated($0) }
        welcomeReturn.begin(over: source.current)
        frontApps = source
    }

    /// The app is ending with the guide open, as when macOS quits it to apply a permission: the guide opens again.
    func interrupt() {
        isInterrupted = true
        frontApps = nil
        guide.keepProgress = nil
    }

    func end() {
        guard !isInterrupted else { return }

        frontApps = nil
        guide.keepProgress = nil
        guide.visible = false
        record.close()
    }
}
