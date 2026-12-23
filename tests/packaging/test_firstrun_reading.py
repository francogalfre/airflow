from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from tools.checks.firstrun.__main__ import is_throwaway
from tools.checks.firstrun.commands import CommandFailed, run_command
from tools.checks.firstrun.core import ask, name_answer
from tools.checks.firstrun.crashes import explain_crash, list_crash_reports
from tools.checks.firstrun.evidence import summarize
from tools.checks.firstrun.inspection import describe_absence, describe_window, has_ended, new_crash_reports
from tools.checks.firstrun.schema import Finding, Observation


def observe(*owners: str, processes: tuple[int, ...] = (7,), reports: tuple[str, ...] = ()) -> Observation:
    return Observation(processes, frozenset(reports), owners, "Airflow")


def write_report(body: dict[str, object]) -> str:
    return json.dumps({"app_name": "Airflow"}) + "\n" + json.dumps(body, indent=1)


def test_the_crash_names_what_failed_and_the_function_of_the_app_that_led_there() -> None:
    frames = [{"symbol": "_dispatch_assert_queue_fail", "imageIndex": 0}, {"imageOffset": 4, "imageIndex": 1},
              {"symbol": "requestMicrophone", "imageIndex": 1}, {"symbol": "main", "imageIndex": 1}]
    report = write_report({"procName": "Airflow", "usedImages": [{"base": 1}, {"name": "Airflow"}],
                           "exception": {"type": "EXC_BREAKPOINT"}, "faultingThread": 1,
                           "threads": [{"frames": [{"symbol": "main"}]}, {"frames": frames}]})

    assert explain_crash(report) == (
        "EXC_BREAKPOINT in _dispatch_assert_queue_fail, called from requestMicrophone")


def test_a_crash_report_without_threads_still_names_the_exception() -> None:
    assert explain_crash(write_report({"exception": {"type": "EXC_CRASH"}})) == "EXC_CRASH"


def test_a_crash_report_cut_short_is_said_to_be_unreadable() -> None:
    assert explain_crash('{"app_name": "Airflow"}\n{"exception"') == (
        "macOS wrote a crash report that could not be read")


def test_only_the_first_window_of_the_screen_is_in_front() -> None:
    assert describe_window(observe("Airflow", "Finder")) is None
    assert describe_window(observe("System Settings", "Airflow")) == "the welcome window was behind System Settings"
    assert describe_window(observe("Finder")) == "the welcome window was not on the screen"
    assert describe_window(observe()) == "the welcome window was not on the screen"


def test_a_window_behind_another_one_is_not_missing() -> None:
    assert describe_absence(observe("System Settings", "Airflow")) is None
    assert describe_absence(observe("System Settings")) == "the welcome window was not on the screen"


def test_only_the_crash_reports_of_the_app_count(tmp_path: Path) -> None:
    for name in ("Airflow-2026-12-23.ips", "SomeOtherProcess-1.ips", "Airflow-notes.txt"):
        (tmp_path / name).touch()

    assert list_crash_reports(tmp_path) == {"Airflow-2026-12-23.ips"}


def test_a_command_that_fails_does_not_tell_its_arguments() -> None:
    with pytest.raises(CommandFailed) as failure:
        run_command([sys.executable, "-c", "raise SystemExit(1)", "a password"])

    assert "a password" not in str(failure.value)


def test_a_core_that_is_not_there_is_an_answer(tmp_path: Path) -> None:
    (tmp_path / "core").mkdir()

    assert ask(tmp_path).startswith("nothing, because its Python did not start")


def test_another_copy_does_not_hide_that_the_first_one_ended() -> None:
    assert has_ended(observe(processes=(7,)), observe(processes=(8,)))
    assert not has_ended(observe(processes=(7,)), observe(processes=(7, 8)))


def test_reports_from_before_the_run_do_not_count() -> None:
    assert new_crash_reports(observe(reports=("old",)), observe(reports=("old", "new"))) == ("new",)


def test_the_core_is_ready_only_when_it_says_so() -> None:
    assert name_answer(['{"v": 1, "type": "ready"}', '{"v": 1, "type": "state"}'], "loading") == "ready"
    assert name_answer(['{"v": 1, "type": "error"}'], "") == "error"
    assert name_answer([], "Traceback\nImportError: no module") == "ImportError: no module"
    assert name_answer([], "") == "nothing"
    assert name_answer(["loading", '{"type": "ready"}'], "") == "ready"
    assert name_answer(["loading"], "") == "a line that is not a record"
    assert name_answer(["3"], "") == "a line that is not a record"


def test_the_summary_begins_with_the_first_problem() -> None:
    summary = summarize([Finding("microphone", "Airflow closed by itself"), Finding("core", "no answer")], ["x"])

    assert summary.splitlines()[0] == "The first run failed at the step microphone: Airflow closed by itself."
    assert "- core: no answer" in summary


def test_a_run_that_did_not_go_as_for_a_person_says_so_in_its_first_line() -> None:
    assert summarize([], []).splitlines()[0] == "The first run works on a clean Mac."
    assert "read the notes" in summarize([], ["the switch did not move"]).splitlines()[0]


def test_the_mac_of_a_person_is_never_driven() -> None:
    assert is_throwaway({"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted"})
    assert not is_throwaway({"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"})
    assert not is_throwaway({})
