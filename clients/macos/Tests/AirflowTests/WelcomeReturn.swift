import Testing

@testable import Airflow

private let settings = FrontApp(bundleIdentifier: FrontApp.settingsIdentifier, isOrdinary: true)
private let browser = FrontApp(bundleIdentifier: "com.example.browser", isOrdinary: true)
private let systemQuestion = FrontApp(bundleIdentifier: "com.example.question", isOrdinary: false)

@MainActor private final class Desk {
    var isGivingPermissions = true
    private(set) var returns = 0
    private(set) lazy var welcome = WelcomeReturn(
        isGivingPermissions: { self.isGivingPermissions }, bringBack: { self.returns += 1 })
}

@MainActor @Test func accessibilityBringsTheGuideBackOverSystemSettings() {
    let desk = Desk()
    desk.welcome.activated(settings)

    desk.welcome.granted([.accessibility])

    #expect(desk.returns == 1)
}

@MainActor @Test func theMicrophoneQuestionBringsTheGuideBack() {
    let desk = Desk()
    desk.welcome.begin(over: browser)

    desk.welcome.granted([.microphone])

    #expect(desk.returns == 1)
}

@MainActor @Test(arguments: [GuidePermission.inputMonitoring, .screenRecording, .microphone])
func theGuideDoesNotCoverTheQuestionThatFollowsASwitch(_ permission: GuidePermission) {
    let desk = Desk()
    desk.welcome.activated(settings)

    desk.welcome.granted([permission])
    desk.welcome.activated(systemQuestion)
    #expect(desk.returns == 0)

    desk.welcome.activated(browser)
    #expect(desk.returns == 1)
}

@MainActor @Test func aGuideOpenedOverSystemSettingsKnowsItIsThere() {
    let desk = Desk()
    desk.welcome.begin(over: settings)

    desk.welcome.granted([.inputMonitoring])

    #expect(desk.returns == 0)
}

@MainActor @Test func leavingSystemSettingsBringsTheGuideBackOncePerVisit() {
    let desk = Desk()
    desk.welcome.activated(settings)

    desk.welcome.activated(browser)
    desk.welcome.activated(browser)

    #expect(desk.returns == 1)
}

@MainActor @Test func systemSettingsDoesNotMoveTheGuideAfterThePermissions() {
    let desk = Desk()
    desk.isGivingPermissions = false
    desk.welcome.activated(settings)

    desk.welcome.activated(browser)

    #expect(desk.returns == 0)
}

@MainActor @Test func theLastPermissionStillBringsTheGuideBackOnce() {
    let desk = Desk()
    desk.welcome.activated(settings)
    desk.isGivingPermissions = false
    desk.welcome.granted([.inputMonitoring])

    desk.welcome.activated(browser)
    #expect(desk.returns == 1)

    desk.welcome.activated(settings)
    desk.welcome.activated(browser)
    #expect(desk.returns == 1)
}

@MainActor private final class FakeWindow: ReturningWindow {
    var isMiniaturized: Bool
    private(set) var steps: [String] = []

    init(isMiniaturized: Bool) { self.isMiniaturized = isMiniaturized }

    func deminiaturize(_ sender: Any?) { steps.append("deminiaturize") }
    func orderFrontRegardless() { steps.append("front") }
}

@MainActor @Test func aWindowComesBackWithoutActivatingTheApp() {
    let window = FakeWindow(isMiniaturized: false)

    bringForward(window)

    #expect(window.steps == ["front"])
}

@MainActor @Test func aMinimizedWindowLeavesTheDockFirst() {
    let window = FakeWindow(isMiniaturized: true)

    bringForward(window)

    #expect(window.steps == ["deminiaturize", "front"])
}
