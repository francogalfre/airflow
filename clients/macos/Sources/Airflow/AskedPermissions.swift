/// The permissions macOS gives from a switch in System Settings instead of its own question.
enum SwitchedPermission: String {
    case accessibility, inputMonitoring, screenRecording
}

/// Remembers which permissions macOS already asked for, so asking twice opens the switch instead of doing nothing.
@MainActor final class AskedPermissions {
    private let flags: any FlagStore
    private var askedNow: Set<SwitchedPermission> = []

    init(flags: any FlagStore) { self.flags = flags }

    /// Whether this running copy already showed the question.
    func isAskedNow(_ permission: SwitchedPermission) -> Bool { askedNow.contains(permission) }

    /// Whether any copy ever showed the question.
    func isAskedEver(_ permission: SwitchedPermission) -> Bool { flags.bool(forKey: key(permission)) }

    func remember(_ permission: SwitchedPermission) {
        askedNow.insert(permission)
        flags.set(true, forKey: key(permission))
    }

    private func key(_ permission: SwitchedPermission) -> String { "AirflowDidAsk.\(permission.rawValue)" }
}
