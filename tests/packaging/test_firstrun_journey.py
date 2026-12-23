from __future__ import annotations

from tests.support.firstrun_fakes import FakeMac
from tools.checks.firstrun.journey import Journey
from tools.checks.firstrun.schema import Finding


def test_a_healthy_first_run_has_nothing_to_report() -> None:
    mac = FakeMac()
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes == []


def test_the_app_closing_after_the_microphone_answer_ends_the_run_with_its_reason() -> None:
    mac = FakeMac(closes_when_answered=True)

    findings = Journey(mac, mac).run()

    assert findings == (Finding("microphone", "Airflow closed by itself: the reason in Airflow-1.ips"),)
    assert mac.pictures[-1].endswith("microphone-end")


def test_a_window_left_behind_settings_is_reported_and_the_run_goes_on() -> None:
    mac = FakeMac(stays_behind_settings=True)

    findings = Journey(mac, mac).run()

    assert [finding.step for finding in findings] == ["accessibility", "input-monitoring", "screen-recording"]
    assert {finding.sentence for finding in findings} == {"the welcome window was behind System Settings"}
    assert mac.pictures[-1].endswith("no-network-after")


def test_an_app_that_does_not_come_back_after_quitting_is_reported() -> None:
    mac = FakeMac(forgets_to_open_again=True)

    findings = Journey(mac, mac).run()

    assert findings == (Finding("input-monitoring", "Airflow did not open again after macOS quit it"),)


def test_a_core_that_does_not_answer_ready_is_reported() -> None:
    mac = FakeMac(core_answer="error")

    findings = Journey(mac, mac).run()

    assert findings == (Finding("core", "the installed core did not answer ready, it answered error"),)


def test_the_network_comes_back_after_the_run_without_it() -> None:
    mac = FakeMac()

    Journey(mac, mac).run()

    assert mac.network_changes == [False, True]


def test_a_front_window_in_an_inactive_app_is_a_note_and_not_a_failure() -> None:
    mac = FakeMac(active_application="Finder")
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes[0] == "open: the window was in front, but the active app was Finder"


def test_a_window_that_does_not_come_back_after_quit_and_reopen_is_reported() -> None:
    mac = FakeMac(forgets_the_window=True)

    findings = Journey(mac, mac).run()

    assert findings[0].step == "input-monitoring"
    assert "the welcome window was not on the screen" in {finding.sentence for finding in findings}


def test_a_switch_that_does_not_move_is_replaced_by_the_database_and_noted() -> None:
    mac = FakeMac(has_locked_switches=True)
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes[0] == (
        "accessibility: the switch did not move, so the permission was written in the database")


def test_a_permission_that_came_with_another_one_is_not_asked_again() -> None:
    mac = FakeMac(granted={"kTCCServiceListenEvent"})
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes == ["input-monitoring: macOS already allowed it with an earlier permission"]


def test_every_switch_that_asks_for_a_password_is_signed_by_the_administrator_of_the_run() -> None:
    mac = FakeMac(asks_for_password=True)

    assert Journey(mac, mac).run() == ()
    assert mac.signed_by == ["firstrun"] * 3


def test_a_question_of_macos_that_comes_before_settings_is_accepted() -> None:
    mac = FakeMac(asks_before_settings=True)

    assert Journey(mac, mac).run() == ()


def test_a_reading_slower_than_its_wait_is_tried_once_more() -> None:
    mac = FakeMac()
    answers = [False, True]

    def read_slowly() -> bool:
        mac.wait(30)
        return answers.pop(0)

    assert Journey(mac, mac).waits_until(read_slowly, 5)


def test_a_window_that_learns_late_that_a_permission_was_given_does_not_wait_for_settings() -> None:
    mac = FakeMac(comes_late="kTCCServiceListenEvent")
    journey = Journey(mac, mac)

    assert journey.run() == ()
    assert journey.notes == ["input-monitoring: macOS already allowed it with an earlier permission"]
