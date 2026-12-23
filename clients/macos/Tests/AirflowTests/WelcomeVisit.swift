import AirflowSetup
import AirflowUI
import Foundation
import Testing

@testable import Airflow

private struct GivenAccess: Access {
    var microphoneState = MicrophoneState.granted
    var accessibility = true
    var inputMonitoring = true
    var screenRecording = true
    func requestMicrophone() {}
    func requestAccessibility() {}
    func requestInputMonitoring() {}
    func openScreenRecording() {}
}

@MainActor private final class FakeFrontApps: FrontAppSource {
    var current: FrontApp?
    let changed: (FrontApp) -> Void

    init(changed: @escaping (FrontApp) -> Void) { self.changed = changed }
}

@MainActor private final class Stay {
    let guide = Guide(setup: Setup(source: .development, root: URL(filePath: "/unused")), strings: Strings(language: "en"))
    let flags = FakeFlags()
    let permissions: Permissions
    private(set) weak var frontApps: FakeFrontApps?
    private(set) var returns = 0
    private(set) lazy var visit = WelcomeVisit(
        guide: guide, record: WelcomeRecord(flags: flags), permissions: permissions,
        watchFrontApp: { [unowned self] changed in
            let source = FakeFrontApps(changed: changed)
            frontApps = source
            return source
        },
        bringBack: { [unowned self] in returns += 1 })

    init() { permissions = Permissions(guide: guide, access: GivenAccess()) }

    func visitSettings() {
        frontApps?.changed(FrontApp(bundleIdentifier: FrontApp.settingsIdentifier, isOrdinary: true))
        frontApps?.changed(FrontApp(bundleIdentifier: "com.example.browser", isOrdinary: true))
    }
}

@MainActor @Test func aStayInTheGuideKeepsEachStep() {
    let stay = Stay()
    stay.visit.begin()
    stay.guide.practice.move(2)
    stay.visit.end()
    #expect(!stay.guide.visible)

    stay.guide.practice = Practice()
    stay.visit.begin()

    #expect(stay.guide.visible)
    #expect(stay.guide.practice.step == 2)
}

@MainActor @Test func aGuideThatWasLeftDoesNotOpenByItself() {
    let stay = Stay()
    stay.visit.begin()
    stay.visit.end()
    var openings = 0

    WelcomeRecord(flags: stay.flags).open(for: stay.guide) { openings += 1 }

    #expect(openings == 0)
}

@MainActor @Test func aGuideThatClosedBecauseTheAppQuitOpensAgainOnItsStep() {
    let stay = Stay()
    stay.guide.microphone = true
    stay.guide.accessibility = true
    stay.guide.inputMonitoring = true
    stay.visit.begin()
    stay.guide.practice.move(2)
    stay.visit.interrupt()
    stay.visit.end()
    stay.guide.practice = Practice()
    let record = WelcomeRecord(flags: stay.flags)
    var openings = 0

    record.open(for: stay.guide) {
        record.begin(stay.guide)
        openings += 1
    }

    #expect(openings == 1)
    #expect(stay.guide.practice.step == 2)
}

@MainActor @Test func somethingAllowedDuringTheStayBringsTheGuideBack() {
    let stay = Stay()
    stay.visit.begin()
    stay.guide.accessibility = false

    stay.permissions.refresh()

    #expect(stay.returns == 1)
}

@MainActor @Test func somethingAllowedAfterTheStayBringsNothingBack() {
    let stay = Stay()
    stay.visit.begin()
    stay.visit.end()
    stay.guide.accessibility = false

    stay.permissions.refresh()

    #expect(stay.returns == 0)
    #expect(stay.frontApps == nil)
}

@MainActor @Test func leavingSystemSettingsBringsTheGuideBackOnlyWhileAPermissionIsMissing() {
    let stay = Stay()
    stay.visit.begin()

    stay.visitSettings()
    #expect(stay.returns == 0)

    stay.guide.screenRecording = false
    stay.visitSettings()
    #expect(stay.returns == 1)

    stay.guide.practice.move(1)
    stay.visitSettings()
    #expect(stay.returns == 1)
}
