import AVFoundation
import Foundation
import AirflowSetup
import AirflowUI
import Testing

@testable import Airflow

@MainActor private final class FakeAccess: Access {
    var microphoneState: MicrophoneState = .notAsked
    var accessibility = false
    var inputMonitoring = false
    var screenRecording = false
    private(set) var requests: [String] = []

    func requestMicrophone() { requests.append("microphone") }
    func requestAccessibility() { requests.append("accessibility") }
    func requestInputMonitoring() { requests.append("inputMonitoring") }
    func openScreenRecording() { requests.append("screenRecording") }
}

@MainActor private func makeGuide() -> Guide {
    Guide(setup: Setup(source: .development, root: URL(filePath: "/unused")), strings: Strings(language: "en"))
}

@MainActor @Test func readingInputMonitoringDoesNotPromptUntilTheRowIsUsed() {
    let guide = makeGuide()
    let access = FakeAccess()
    _ = Permissions(guide: guide, access: access)

    #expect(!guide.inputMonitoring)
    #expect(access.requests.isEmpty)

    guide.request(.inputMonitoring)
    #expect(access.requests == ["inputMonitoring"])
    #expect(!guide.granted)
}

@MainActor @Test func grantedInputMonitoringCompletesTheRequiredPermissions() {
    let guide = makeGuide()
    let access = FakeAccess()
    access.microphoneState = .granted
    access.accessibility = true
    access.inputMonitoring = true
    _ = Permissions(guide: guide, access: access)

    #expect(guide.inputMonitoring)
    #expect(guide.granted)
    #expect(!guide.needsWelcome(previouslyShown: true))
    #expect(access.requests.isEmpty)
}

@MainActor @Test func somethingAllowedIsToldOnceAndNothingTakenAwayIs() {
    let guide = makeGuide()
    let access = FakeAccess()
    access.microphoneState = .granted
    let permissions = Permissions(guide: guide, access: access)
    var told: [Set<GuidePermission>] = []
    permissions.granted = { told.append($0) }

    permissions.refresh()
    access.accessibility = true
    permissions.refresh()
    permissions.refresh()
    access.accessibility = false
    permissions.refresh()

    #expect(told == [[.accessibility]])
}

/// Every question and every reading is replaced, so nothing is asked on this Mac.
@MainActor private func makeSystemAccess(_ steps: Steps, flags: FakeFlags, isListeningAnswered: Bool = false) -> SystemAccess {
    SystemAccess(
        openSettings: { steps.taken.append(String($0.absoluteString.split(separator: "?").last ?? "")) }, asked: AskedPermissions(flags: flags),
        askForAccessibility: { steps.taken.append("asked") }, askForInputMonitoring: { steps.taken.append("asked") },
        askForScreenRecording: { steps.taken.append("asked") }, readAccessibility: { false },
        readInputMonitoring: { false }, readScreenRecording: { false },
        isInputMonitoringAnswered: { isListeningAnswered })
}

@MainActor private final class Steps {
    var taken: [String] = []
}

@MainActor @Test func accessibilityShowsOneThingAtATime() {
    let steps = Steps()
    let access = makeSystemAccess(steps, flags: FakeFlags())

    access.requestAccessibility()
    #expect(steps.taken == ["asked"])

    access.requestAccessibility()
    #expect(steps.taken == ["asked", "Privacy_Accessibility"])
}

@MainActor @Test func inputMonitoringShowsOneThingAtATime() {
    let steps = Steps()
    let access = makeSystemAccess(steps, flags: FakeFlags())

    access.requestInputMonitoring()
    #expect(steps.taken == ["asked"])

    access.requestInputMonitoring()
    #expect(steps.taken == ["asked", "Privacy_ListenEvent"])
}

@MainActor @Test func inputMonitoringAnsweredBeforeThisLaunchOpensItsSwitch() {
    let steps = Steps()

    makeSystemAccess(steps, flags: FakeFlags(), isListeningAnswered: true).requestInputMonitoring()

    #expect(steps.taken == ["Privacy_ListenEvent"])
}

@MainActor @Test func screenRecordingOpensItsSwitchOnceTheQuestionWasShownByAnyLaunch() {
    let steps = Steps()
    let flags = FakeFlags()

    makeSystemAccess(steps, flags: flags).openScreenRecording()
    #expect(steps.taken == ["asked"])

    steps.taken = []
    makeSystemAccess(steps, flags: flags).openScreenRecording()
    #expect(steps.taken == ["asked", "Privacy_ScreenCapture"])
}

@MainActor @Test func screenRecordingOpensItsSwitchAtOnceAfterAnEarlierVersion() {
    let steps = Steps()
    let flags = FakeFlags()
    AskedPermissions(flags: flags).begin(afterEarlierVersion: true)

    makeSystemAccess(steps, flags: flags).openScreenRecording()

    #expect(steps.taken == ["asked", "Privacy_ScreenCapture"])
}

/// The second launch finds what the first one left on disk, which is not an earlier version.
@MainActor @Test func screenRecordingAsksFirstOnANewInstallation() {
    let steps = Steps()
    let flags = FakeFlags()
    AskedPermissions(flags: flags).begin(afterEarlierVersion: false)
    AskedPermissions(flags: flags).begin(afterEarlierVersion: true)

    makeSystemAccess(steps, flags: flags).openScreenRecording()

    #expect(steps.taken == ["asked"])
}

@MainActor @Test func screenRecordingIsReadWithoutWaitingForTheCore() {
    let guide = makeGuide()
    let access = FakeAccess()
    access.screenRecording = true
    _ = Permissions(guide: guide, access: access)

    #expect(guide.isScreenRecordingGranted)
    #expect(access.requests.isEmpty)
}

@Test func theAppIsOpenedAgainByItsPathOnceThisCopyEnded() throws {
    let bundle = URL(filePath: "/Applications/Air flow.app")
    let relaunch = try #require(Relaunch(bundle: bundle, processIdentifier: 42))

    #expect(Array(relaunch.arguments.suffix(2)) == ["42", "/Applications/Air flow.app"])
    #expect(!relaunch.arguments[1].contains("Air flow") && !relaunch.arguments[1].contains("42"))
    #expect(Relaunch(bundle: URL(filePath: "/usr/local/bin/airflow"), processIdentifier: 42) == nil)
}

/// The question itself is replaced, so nothing is asked on this Mac; the answer arrives as macOS sends it.
@Test @MainActor func theAnswerToTheMicrophoneQuestionCanArriveOnAnotherThread() async throws {
    let method = try #require(class_getClassMethod(
        AVCaptureDevice.self, NSSelectorFromString("requestAccessForMediaType:completionHandler:")))
    let answered = AsyncStream<Void>.makeStream()
    let answerLater: @convention(block) (AnyObject, NSString, @escaping @convention(block) (Bool) -> Void) -> Void = {
        _, _, answer in
        let reply = UncheckedReply(answer: answer)
        DispatchQueue.global().async {
            reply.answer(true)
            answered.continuation.finish()
        }
    }
    let original = method_setImplementation(method, imp_implementationWithBlock(answerLater))
    defer { method_setImplementation(method, original) }

    SystemAccess(openSettings: { _ in }, asked: AskedPermissions(flags: FakeFlags()), readMicrophone: { .notAsked }).requestMicrophone()

    for await _ in answered.stream {}
}

private struct UncheckedReply: @unchecked Sendable {
    let answer: (Bool) -> Void
}
