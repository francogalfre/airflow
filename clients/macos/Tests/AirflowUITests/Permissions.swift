@testable import AirflowUI
import Testing

@Test(arguments: [
    (MicrophoneState.notAsked, PermissionAction.askSystem),
    (MicrophoneState.refused, PermissionAction.openSettings),
    (MicrophoneState.granted, PermissionAction.nothing),
])
func theMicrophoneAsksTheSystemOnlyBeforeTheFirstDecision(
    _ state: MicrophoneState, _ expected: PermissionAction) {
    #expect(microphoneAction(for: state) == expected)
}

@Test(arguments: [
    (false, false, PermissionAction.askSystem),
    (false, true, PermissionAction.openSettings),
    (true, false, PermissionAction.nothing),
    (true, true, PermissionAction.nothing),
])
func aSwitchedPermissionAsksOnceAndThenOpensItsSwitch(
    _ granted: Bool, _ asked: Bool, _ expected: PermissionAction) {
    #expect(switchAction(granted: granted, asked: asked) == expected)
}

@Test(arguments: [
    (false, true, true, false, false),
    (true, false, true, false, false),
    (true, true, false, false, false),
    (true, true, true, true, false),
    (true, true, true, false, true),
])
func theCoreStartsAfterSkippingOnlyWithBothPermissionsAndTheSetup(
    _ skipped: Bool, _ granted: Bool, _ setupDone: Bool, _ windowVisible: Bool, _ expected: Bool) {
    #expect(
        shouldStartAfterOnboarding(skipped: skipped, granted: granted, setupDone: setupDone,
                                   windowVisible: windowVisible) == expected)
}
