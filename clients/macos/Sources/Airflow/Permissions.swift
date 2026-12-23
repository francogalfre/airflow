import AVFoundation
import ApplicationServices
import CoreGraphics
import IOKit.hid
import AirflowUI
import SwiftUI

// The value of kAXTrustedCheckOptionPrompt; the C global is not concurrency-safe in Swift 6.
private let accessibilityPromptKey = "AXTrustedCheckOptionPrompt"

@MainActor protocol Access {
    var microphoneState: MicrophoneState { get }
    var accessibility: Bool { get }
    var inputMonitoring: Bool { get }
    var screenRecording: Bool { get }
    func requestMicrophone()
    func requestAccessibility()
    func requestInputMonitoring()
    func openScreenRecording()
}

struct SystemAccess: Access {
    let openSettings: (URL) -> Void
    let asked: AskedPermissions
    var askForAccessibility: () -> Void = {
        _ = AXIsProcessTrustedWithOptions([accessibilityPromptKey: true] as CFDictionary)
    }
    var askForInputMonitoring: () -> Void = { _ = CGRequestListenEventAccess() }
    var askForScreenRecording: () -> Void = { _ = CGRequestScreenCaptureAccess() }
    var readAccessibility: () -> Bool = AXIsProcessTrusted
    var readInputMonitoring: () -> Bool = CGPreflightListenEventAccess
    var readScreenRecording: () -> Bool = CGPreflightScreenCaptureAccess
    var isInputMonitoringAnswered: () -> Bool = {
        IOHIDCheckAccess(kIOHIDRequestTypeListenEvent) != kIOHIDAccessTypeUnknown
    }
    var readMicrophone: () -> MicrophoneState = { Self.state(of: AVCaptureDevice.authorizationStatus(for: .audio)) }
    var microphoneState: MicrophoneState { readMicrophone() }
    var accessibility: Bool { readAccessibility() }
    var inputMonitoring: Bool { readInputMonitoring() }
    var screenRecording: Bool { readScreenRecording() }

    func requestMicrophone() {
        switch microphoneAction(for: microphoneState) {
        case .askSystem:
            // macOS answers on a thread of its own, so the answer cannot belong to the main actor.
            AVCaptureDevice.requestAccess(for: .audio) { @Sendable _ in }
        case .openSettings:
            openPane("Microphone")
        case .nothing:
            break
        }
    }

    /// macOS shows this question every time, so a second request in the same run goes to the switch.
    func requestAccessibility() {
        let action = switchAction(granted: accessibility, asked: asked.isAskedNow(.accessibility))
        perform(action, for: .accessibility, pane: "Accessibility", ask: askForAccessibility)
    }

    /// macOS shows this question only once, and tells whether it was answered.
    func requestInputMonitoring() {
        let wasAsked = asked.isAskedNow(.inputMonitoring) || isInputMonitoringAnswered()
        let action = switchAction(granted: inputMonitoring, asked: wasAsked)
        perform(action, for: .inputMonitoring, pane: "ListenEvent", ask: askForInputMonitoring)
    }

    /// macOS shows this question only once and does not tell whether it did. Asking again shows nothing, and lists the
    /// app again if its entry was removed.
    func openScreenRecording() {
        let wasAsked = screenRecording || asked.isAskedEver(.screenRecording)
        if wasAsked { askForScreenRecording() }
        let action = switchAction(granted: false, asked: wasAsked)
        perform(action, for: .screenRecording, pane: "ScreenCapture", ask: askForScreenRecording)
    }

    private func perform(_ action: PermissionAction, for permission: SwitchedPermission, pane: String, ask: () -> Void) {
        switch action {
        case .askSystem:
            asked.remember(permission)
            ask()
        case .openSettings:
            openPane(pane)
        case .nothing:
            break
        }
    }

    private static func state(of status: AVAuthorizationStatus) -> MicrophoneState {
        switch status {
        case .notDetermined: .notAsked
        case .authorized: .granted
        default: .refused
        }
    }

    private func openPane(_ name: String) {
        let address = "x-apple.systempreferences:com.apple.preference.security?Privacy_\(name)"
        if let url = URL(string: address) { openSettings(url) }
    }
}

@MainActor final class Permissions {
    private let guide: Guide
    private let access: any Access
    private var polling: Task<Void, Never>?
    /// Told once for each reading in which something missing turned out allowed.
    var granted: ((Set<GuidePermission>) -> Void)?

    init(guide: Guide, access: any Access) {
        self.guide = guide
        self.access = access
        guide.grantMicrophone = access.requestMicrophone
        guide.grantAccessibility = access.requestAccessibility
        guide.grantInputMonitoring = access.requestInputMonitoring
        guide.grantScreenRecording = access.openScreenRecording
        refresh()
        startPolling()
    }

    /// Keep the four permission states fresh for as long as the app runs.
    func observe() async {
        startPolling()
    }

    private func startPolling() {
        guard polling == nil else { return }
        polling = Task { [weak self] in
            while let self, !Task.isCancelled {
                self.refresh()
                do { try await Task.sleep(for: .seconds(1)) } catch { return }
            }
        }
    }

    private var grantedPermissions: Set<GuidePermission> {
        let states: [(GuidePermission, Bool)] = [
            (.microphone, guide.microphone), (.accessibility, guide.accessibility),
            (.inputMonitoring, guide.inputMonitoring), (.screenRecording, guide.screenRecording),
        ]

        return Set(states.filter(\.1).map(\.0))
    }

    func refresh() {
        let state = access.microphoneState
        let trusted = access.accessibility
        let listening = access.inputMonitoring
        let recording = access.screenRecording
        let needsSettings = state == .refused
        let changed = guide.microphone != (state == .granted) || guide.accessibility != trusted
            || guide.inputMonitoring != listening || guide.screenRecording != recording || guide.microphoneNeedsSettings != needsSettings
        guard changed else { return }

        let before = grantedPermissions
        guide.microphone = state == .granted
        guide.accessibility = trusted
        guide.inputMonitoring = listening
        guide.screenRecording = recording
        guide.microphoneNeedsSettings = needsSettings
        let added = grantedPermissions.subtracting(before)
        if !added.isEmpty { granted?(added) }
        Task { [weak guide] in await guide?.refreshPermissions() }
    }
}
