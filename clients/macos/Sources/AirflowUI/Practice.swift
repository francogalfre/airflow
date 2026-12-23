import Foundation

/// What the person answered in the direct-action example.
package enum MailAnswer: String, Codable, Sendable {
    case trySend
    case skip
}

/// What is kept of the guide between two launches.
package struct PracticeProgress: Codable, Equatable, Sendable {
    package var step: Int
    package var completed: Set<Int>
    package var mailAnswer: MailAnswer?

    package var isOnLastStep: Bool { step >= Practice.steps.upperBound }

    package init(step: Int, completed: Set<Int>, mailAnswer: MailAnswer? = nil) {
        self.step = step
        self.completed = completed
        self.mailAnswer = mailAnswer
    }
}

package struct Practice {
    fileprivate static let steps = 0...5

    package var step = 0
    package var completed: Set<Int> = [5]
    package var started: Set<Int> = []
    package var mailAnswer: MailAnswer?
    private var pressed: ContinuousClock.Instant?
    private var escape: ContinuousClock.Instant?
    var holding: Bool { pressed != nil }
    package var progress: PracticeProgress {
        PracticeProgress(step: step, completed: completed, mailAnswer: mailAnswer)
    }

    package init() {}

    /// Continue from kept progress, which may name steps this version does not have.
    package init(_ progress: PracticeProgress) {
        step = Self.clamped(progress.step)
        completed.formUnion(progress.completed.intersection(Self.steps))
        mailAnswer = progress.mailAnswer
    }

    package mutating func hold(_ down: Bool, at now: ContinuousClock.Instant = .now) {
        guard step == 1 || step == 2 else { return }
        started.insert(step)
        if down {
            pressed = pressed ?? now
            return
        }
        if let pressed, now - pressed > .milliseconds(350) { completed.insert(step) }
        pressed = nil
    }

    package mutating func cancelHold() { pressed = nil }

    package mutating func stop(at now: ContinuousClock.Instant = .now) {
        guard step == 4 else { return }
        started.insert(step)
        if let escape, now - escape < .milliseconds(600) { completed.insert(step) }
        escape = now
    }

    package mutating func answerMail(_ answer: MailAnswer) {
        mailAnswer = answer
        completed.insert(3)
    }

    package mutating func move(_ offset: Int) {
        pressed = nil
        escape = nil
        started.removeAll()
        step = Self.clamped(step + offset)
    }

    private static func clamped(_ step: Int) -> Int {
        min(steps.upperBound, max(steps.lowerBound, step))
    }
}
