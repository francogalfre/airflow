from __future__ import annotations

import pytest

from tests.support import firstrun_flaws as flaws
from tests.support.firstrun_fakes import FakeMac
from tools.checks.firstrun.journey import MICROPHONE, SETTINGS_PERMISSIONS, Journey
from tools.checks.firstrun.schema import Finding, Permission

CLOSED = "Airflow closed by itself: the reason in Airflow-1.ips"
MISSING = "the welcome window was not on the screen"


@pytest.mark.parametrize("permission", (MICROPHONE, *SETTINGS_PERMISSIONS), ids=lambda permission: permission.name)
def test_a_crash_right_after_a_button_is_the_only_problem_told(permission: Permission) -> None:
    mac = flaws.ClosesOnPress(closing_button=permission.button)
    journey = Journey(mac, mac)

    assert journey.run() == (Finding(permission.name, CLOSED),)
    assert journey.notes == []


def test_a_window_that_does_not_return_after_settings_close_is_reported_at_every_permission() -> None:
    mac = flaws.LosesWindowWithSettings()

    findings = Journey(mac, mac).run()

    assert findings == tuple(Finding(permission.name, MISSING) for permission in SETTINGS_PERMISSIONS)


@pytest.mark.parametrize(("mac", "finding"), [
    (flaws.IgnoresQuit(), Finding("input-monitoring", "Airflow did not quit when it was asked to")),
    (flaws.IgnoresQuit(granted={permission.service for permission in SETTINGS_PERMISSIONS}),
     Finding("core", "Airflow did not quit when it was asked to")),
    (flaws.HasBrokenNetworkCommand(),
     Finding("no-network", "the check itself failed: CommandFailed: sudo sed failed: ")),
    (flaws.AnswersSecondPress(silent_presses=2), Finding("input-monitoring", "System Settings did not open")),
    (flaws.HasNoEngine(), Finding("engine", "the engine was not downloaded and started")),
    (flaws.HasNoCoreWithoutNetwork(), Finding("no-network", "the core did not start without a connection")),
    (flaws.ClosesDuringDownload(), Finding("engine", CLOSED)),
    (flaws.LeavesReportWhileAlive(), Finding("microphone", CLOSED)),
    (flaws.ForgetsMicrophone(), Finding("microphone", "the window did not show microphone as allowed")),
    (flaws.ForgetsPermissionWhenReopened(),
     Finding("screen-recording", "the window did not show screen-recording as allowed")),
], ids=lambda value: type(value).__name__ if isinstance(value, FakeMac) else "")
def test_each_flaw_is_told_with_its_own_sentence(mac: FakeMac, finding: Finding) -> None:
    assert Journey(mac, mac).run() == (finding,)


def test_a_button_that_needs_a_second_press_is_noted() -> None:
    mac = flaws.AnswersSecondPress()
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes == ["input-monitoring: the first press of the button showed nothing"]


def test_an_app_that_settings_do_not_list_is_reported_and_the_run_goes_on() -> None:
    mac = flaws.IsNotListed()

    findings = Journey(mac, mac).run()

    assert findings == tuple(Finding(permission.name, "System Settings did not list Airflow")
                             for permission in SETTINGS_PERMISSIONS)


def test_a_copy_that_takes_long_to_quit_is_not_taken_for_the_new_one() -> None:
    mac = flaws.QuitsSlowly()

    assert Journey(mac, mac).run() == ()
