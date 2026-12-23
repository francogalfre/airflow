import Foundation
import AirflowSetup
import AirflowUI
import Testing

@testable import Airflow

@MainActor private func makeGrantedGuide() -> Guide {
    let guide = Guide(setup: Setup(source: .development, root: URL(filePath: "/unused")), strings: Strings(language: "en"))
    guide.microphone = true
    guide.accessibility = true
    guide.inputMonitoring = true
    return guide
}

@MainActor @Test func theGuideReturnsAfterMacOSReopensTheAppInTheMiddleOfIt() {
    let flags = FakeFlags()
    var openings = 0

    WelcomeRecord(flags: flags).open(for: makeGrantedGuide()) { openings += 1 }
    WelcomeRecord(flags: flags).open(for: makeGrantedGuide()) { openings += 1 }

    #expect(openings == 2)
}

@MainActor @Test func theGuideStaysAwayOnceThePersonClosedIt() {
    let flags = FakeFlags()
    var openings = 0
    WelcomeRecord(flags: flags).open(for: makeGrantedGuide()) { openings += 1 }

    WelcomeRecord(flags: flags).close()
    WelcomeRecord(flags: flags).open(for: makeGrantedGuide()) { openings += 1 }

    #expect(openings == 1)
}
