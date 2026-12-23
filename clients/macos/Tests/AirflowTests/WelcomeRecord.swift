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

/// A launch of the app that shares what the earlier ones kept.
@MainActor private func launch(_ flags: FakeFlags, granted: Bool = true) -> Guide? {
    let guide = makeGrantedGuide()
    guide.inputMonitoring = granted
    let record = WelcomeRecord(flags: flags)
    guide.keepProgress = record.keep
    var isShown = false
    record.open(for: guide) {
        record.begin(guide)
        isShown = true
    }

    return isShown ? guide : nil
}

@MainActor @Test func theGuideContinuesOnTheStepWhereTheAppEnded() throws {
    let flags = FakeFlags()
    let interrupted = try #require(launch(flags))
    interrupted.practice.move(3)
    interrupted.practice.answerMail(.skip)

    let reopened = try #require(launch(flags))

    #expect(reopened.practice.step == 3)
    #expect(reopened.practice.completed == [3, 5])
    #expect(reopened.practice.mailAnswer == .skip)
}

@MainActor @Test func aGuideOpenedFromThePanelAlsoReturnsWhenTheAppEnds() throws {
    let flags = FakeFlags()
    WelcomeRecord(flags: flags).close()
    let guide = makeGrantedGuide()
    WelcomeRecord(flags: flags).begin(guide)

    #expect(launch(flags) != nil)
}

@MainActor @Test func aGuideClosedHalfWayStaysUnfinishedAndContinues() throws {
    let flags = FakeFlags()
    let record = WelcomeRecord(flags: flags)
    let guide = try #require(launch(flags))
    guide.practice.move(2)
    record.close()

    #expect(launch(flags) == nil)
    #expect(record.isUnfinished)

    let continued = makeGrantedGuide()
    record.begin(continued)
    #expect(continued.practice.step == 2)
}

@MainActor @Test func aClosedGuideOpensOnThePermissionsWhileOneIsMissing() throws {
    let flags = FakeFlags()
    let guide = try #require(launch(flags))
    guide.practice.move(1)
    guide.practice.completed.insert(1)
    WelcomeRecord(flags: flags).close()

    let reopened = try #require(launch(flags, granted: false))

    #expect(reopened.practice.step == 0)
    #expect(reopened.practice.completed.contains(1))
}

@MainActor @Test func aFinishedGuideForgetsItsStep() throws {
    let flags = FakeFlags()
    let record = WelcomeRecord(flags: flags)
    let guide = try #require(launch(flags))
    guide.practice.move(5)
    record.finish()
    record.close()

    #expect(!record.isUnfinished)
    #expect(launch(flags) == nil)

    let tour = makeGrantedGuide()
    record.begin(tour)
    #expect(tour.practice.step == 0)
    tour.practice.move(2)
    record.close()
    #expect(!record.isUnfinished)
}

@MainActor @Test func unreadableProgressStartsTheGuideFromTheBeginning() {
    let flags = FakeFlags()
    flags.set(Data("not a record".utf8), forKey: "AirflowSetupProgress")
    let guide = makeGrantedGuide()

    WelcomeRecord(flags: flags).begin(guide)

    #expect(guide.practice.step == 0)
}

@Test func keptProgressOfAnotherVersionStaysInsideTheSteps() {
    let practice = Practice(PracticeProgress(step: 40, completed: [1, 40, -2]))

    #expect(practice.step == 5)
    #expect(practice.completed == [1, 5])
}
