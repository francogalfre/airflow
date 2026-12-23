import AppKit
import Testing

@testable import Airflow

@Test func aWindowOnScreenPutsTheAppInTheDock() {
    #expect(resolveActivationPolicy(isOnboardingPresent: true, isSettingsPresent: false) == .regular)
    #expect(resolveActivationPolicy(isOnboardingPresent: false, isSettingsPresent: true) == .regular)
    #expect(resolveActivationPolicy(isOnboardingPresent: true, isSettingsPresent: true) == .regular)
}

@Test func noWindowLeavesTheAppInTheMenuBar() {
    #expect(resolveActivationPolicy(isOnboardingPresent: false, isSettingsPresent: false) == .accessory)
}

@Test(arguments: [
    (true, true, false, true, ReopenTarget.guide),
    (false, true, true, false, .settings),
    (false, false, true, true, .guide),
    (false, false, false, false, .guide),
    (false, false, false, true, .settings),
])
func openingTheAppAgainAlwaysShowsAWindow(
    _ isGuideOpen: Bool, _ isSettingsOpen: Bool, _ isGuideUnfinished: Bool, _ isGranted: Bool,
    _ expected: ReopenTarget) {
    #expect(resolveReopenTarget(isGuideOpen: isGuideOpen, isSettingsOpen: isSettingsOpen,
                                isGuideUnfinished: isGuideUnfinished, isGranted: isGranted) == expected)
}
