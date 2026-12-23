from __future__ import annotations

from tools.checks.firstrun.constants import APP_NAME
from tools.checks.firstrun.schema import Observation


def new_crash_reports(before: Observation, now: Observation) -> tuple[str, ...]:
    """List the crash reports macOS wrote since the journey began, oldest name first."""
    return tuple(sorted(now.crash_reports - before.crash_reports))


def has_ended(before: Observation, now: Observation) -> bool:
    """Tell whether the copy that was running is gone, even when another one replaced it."""
    return not set(before.process_ids) & set(now.process_ids)


def describe_absence(now: Observation) -> str | None:
    """Say that the welcome window is missing, or nothing when it is on the screen, even behind another one."""
    return None if APP_NAME in now.window_owners else "the welcome window was not on the screen"


def describe_window(now: Observation) -> str | None:
    """Say what is wrong with the welcome window, or nothing when it is the first one on the screen."""
    if absence := describe_absence(now):
        return absence

    front = now.window_owners[0]
    if front != APP_NAME:
        return f"the welcome window was behind {front}"

    return None
