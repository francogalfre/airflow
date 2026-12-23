from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from tools.checks.firstrun import constants, inspection
from tools.checks.firstrun.schema import Finding, JourneyEnded, Machine, Observation, Screen


@dataclass
class Following:
    screen: Screen
    machine: Machine
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    before: Observation | None = None
    step: str = ""
    count: int = 0

    def begin(self, step: str) -> None:
        """Name the step that the next checks and pictures belong to."""
        self.step = step
        print(f"step     {step}", flush=True)

    @property
    def baseline(self) -> Observation:
        """The copy to follow and the crash reports that were there before."""
        if self.before is None:
            raise JourneyEnded("the journey has not opened Airflow yet")
        return self.before

    def follow_new_copy(self, sentence: str) -> None:
        """Wait until a copy of the app runs, and take it as the one that must stay alive from here."""
        self.poll(lambda: bool(self.screen.observe().process_ids or self.new_reports()),
                  constants.OPENING_WAIT_IN_SECONDS)
        now = self.screen.observe()
        if not now.process_ids and not self.new_reports():
            raise JourneyEnded(sentence)

        self.before = Observation(now.process_ids, self.baseline.crash_reports, now.window_owners,
                                  now.active_application)
        self.fail_when_ended()

    def quit_and_wait(self) -> None:
        """Quit the app and wait until its copy is gone."""
        self.machine.quit_app()
        self.wait_for_end()

    def wait_for_end(self) -> None:
        """Wait until the copy that was running is gone, which here is not a crash."""
        if not self.poll(lambda: inspection.has_ended(self.baseline, self.screen.observe()),
                         constants.ANSWER_WAIT_IN_SECONDS):
            raise JourneyEnded("Airflow did not quit when it was asked to")

    def check(self, describe: Callable[[Observation], str | None] = inspection.describe_window) -> None:
        """Check that the app is alive, left no crash report and shows its window where it should."""
        self.watch_for_crash()
        self.waits_until(lambda: describe(self.screen.observe()) is None, constants.WINDOW_WAIT_IN_SECONDS)
        self.capture("after")
        now = self.screen.observe()
        problem = describe(now)
        if problem:
            self.report(problem)
        elif now.window_owners[0] == constants.APP_NAME != now.active_application:
            self.notes.append(f"{self.step}: the window was in front, but the active app was {now.active_application}")

    def watch_for_crash(self) -> None:
        """Watch the app for some seconds, because an answer of macOS arrives late."""
        self.waits_until(lambda: False, constants.CRASH_WATCH_IN_SECONDS)

    def new_reports(self) -> tuple[str, ...]:
        """List the crash reports of the app that were not there when the journey began."""
        return inspection.new_crash_reports(self.baseline, self.screen.observe())

    def fail_when_ended(self) -> None:
        """End the journey with the reason macOS wrote when the app is gone."""
        if not inspection.has_ended(self.baseline, self.screen.observe()) and not self.new_reports():
            return

        self.poll(lambda: bool(self.new_reports()), constants.CRASH_REPORT_WAIT_IN_SECONDS)
        reports = self.new_reports()
        reason = self.machine.explain_crash(reports[0]) if reports else "macOS left no crash report"
        raise JourneyEnded(f"Airflow closed by itself: {reason}")

    def require(self, is_true: Callable[[], bool], seconds: float, sentence: str) -> None:
        """End the journey with a sentence when something does not come true in time."""
        if not self.waits_until(is_true, seconds):
            raise JourneyEnded(sentence)

    def waits_until(self, is_true: Callable[[], bool], seconds: float) -> bool:
        """Wait for something of the app, whose own end ends the journey instead of looking like a missing answer."""
        def is_true_while_alive() -> bool:
            if is_true():
                return True
            self.fail_when_ended()
            return False

        return self.poll(is_true_while_alive, seconds)

    def poll(self, is_true: Callable[[], bool], seconds: float) -> bool:
        """Ask again and again until something is true or the time is over."""
        end = self.machine.read_clock() + seconds
        while True:
            is_last_time = self.machine.read_clock() >= end
            if is_true():
                return True
            if is_last_time:
                return False
            self.machine.wait(constants.POLL_IN_SECONDS)

    def report(self, sentence: str) -> None:
        """Add a problem of the step in course, once."""
        finding = Finding(self.step, sentence)
        if finding in self.findings:
            return

        self.findings.append(finding)
        print(f"problem  {self.step}: {sentence}", flush=True)

    def capture(self, moment: str) -> None:
        """Keep a numbered picture of the step in course."""
        self.count += 1
        self.screen.capture(f"{self.count:02d}-{self.step}-{moment}")
