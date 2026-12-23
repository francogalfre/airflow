import Foundation
import AirflowUI

protocol FlagStore: AnyObject {
    func bool(forKey key: String) -> Bool
    func set(_ isOn: Bool, forKey key: String)
    func data(forKey key: String) -> Data?
    func set(_ value: Any?, forKey key: String)
}

extension UserDefaults: FlagStore {}

/// Remembers where the person is in the guide, which macOS can interrupt to apply a permission.
@MainActor struct WelcomeRecord {
    let flags: any FlagStore
    private let closedKey = "AirflowDidShowSetup"
    private let finishedKey = "AirflowDidFinishSetup"
    private let openKey = "AirflowSetupIsOpen"
    private let progressKey = "AirflowSetupProgress"

    init(flags: any FlagStore) { self.flags = flags }

    /// Whether the guide was never closed, or was closed half way.
    var isUnfinished: Bool {
        guard !flags.bool(forKey: finishedKey) else { return false }

        return !flags.bool(forKey: closedKey) || progress != nil
    }

    /// Show the guide until the person closes it once, when it was interrupted, and while a permission is missing.
    func open(for guide: Guide, show: () -> Void) {
        let isInterrupted = flags.bool(forKey: openKey)
        guard isInterrupted || guide.needsWelcome(previouslyShown: flags.bool(forKey: closedKey)) else { return }

        show()
    }

    /// Put the guide where the person left it, or on the permissions when it opens again because one is missing.
    func begin(_ guide: Guide) {
        var kept = progress.map(Practice.init) ?? Practice()
        let isInterrupted = flags.bool(forKey: openKey)
        if !isInterrupted && !guide.granted { kept.step = 0 }

        guide.practice = kept
        flags.set(true, forKey: openKey)
        keep(kept.progress)
    }

    func keep(_ progress: PracticeProgress) {
        guard let data = try? JSONEncoder().encode(progress) else { return }

        flags.set(data, forKey: progressKey)
    }

    /// The person reached the end of the guide.
    func finish() {
        flags.set(true, forKey: finishedKey)
    }

    /// The person left the guide.
    func close() {
        flags.set(true, forKey: closedKey)
        flags.set(false, forKey: openKey)
        if flags.bool(forKey: finishedKey) { flags.set(nil, forKey: progressKey) }
    }

    private var progress: PracticeProgress? {
        flags.data(forKey: progressKey).flatMap { try? JSONDecoder().decode(PracticeProgress.self, from: $0) }
    }
}
