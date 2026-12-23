import AppKit

func resolveActivationPolicy(isOnboardingPresent: Bool, isSettingsPresent: Bool) -> NSApplication.ActivationPolicy {
    isOnboardingPresent || isSettingsPresent ? .regular : .accessory
}

/// The window that answers a person who opens the app while it runs.
enum ReopenTarget {
    case guide, settings
}

/// A window already open comes back as it is. Opening the guide stops the core, so it only opens by itself while the
/// core cannot work without a permission.
func resolveReopenTarget(isGuideOpen: Bool, isSettingsOpen: Bool, isGranted: Bool) -> ReopenTarget {
    if isGuideOpen { return .guide }
    if isSettingsOpen { return .settings }

    return isGranted ? .settings : .guide
}
