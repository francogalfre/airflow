import AppKit

func resolveActivationPolicy(isOnboardingPresent: Bool, isSettingsPresent: Bool) -> NSApplication.ActivationPolicy {
    isOnboardingPresent || isSettingsPresent ? .regular : .accessory
}

/// The window that answers a person who opens the app while it runs.
enum ReopenTarget {
    case guide, settings
}

/// A window already open comes back as it is; opening the guide over the settings would stop the core.
func resolveReopenTarget(isGuideOpen: Bool, isSettingsOpen: Bool, isGuideUnfinished: Bool,
                         isGranted: Bool) -> ReopenTarget {
    if isGuideOpen { return .guide }
    if isSettingsOpen { return .settings }

    return isGuideUnfinished || !isGranted ? .guide : .settings
}
