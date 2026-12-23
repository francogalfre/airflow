from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from tools.checks.firstrun import constants, inspection
from tools.checks.firstrun.schema import (
    Account, Finding, JourneyEnded, Machine, Observation, Permission, Screen,
)

MICROPHONE = Permission("microphone", "permission.microphone.allow", "permission.microphone.state",
                        "kTCCServiceMicrophone", is_applied_on_reopen=False)
SETTINGS_PERMISSIONS = (
    Permission("accessibility", "permission.accessibility.allow", "permission.accessibility.state",
               "kTCCServiceAccessibility", is_applied_on_reopen=False),
    Permission("input-monitoring", "permission.inputMonitoring.allow", "permission.inputMonitoring.state",
               "kTCCServiceListenEvent", is_applied_on_reopen=True),
    Permission("screen-recording", "permission.screenRecording.settings", "permission.screenRecording.state",
               "kTCCServiceScreenCapture", is_applied_on_reopen=True),
)


@dataclass
class Journey:
    screen: Screen
    machine: Machine
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    before: Observation | None = None
    administrator: Account | None = None
    step: str = ""
    count: int = 0

    def run(self) -> tuple[Finding, ...]:
        """Go through the first run as a person would and return what went wrong, in order."""
        try:
            self.open_first_time()
            self.allow_microphone()
            for permission in SETTINGS_PERMISSIONS:
                self.allow_in_settings(permission)
            self.wait_for_engine()
            self.ask_core()
            self.open_without_network()
        except JourneyEnded as ending:
            self.report(str(ending))
            self.capture("end")

        return tuple(self.findings)

    def open_first_time(self) -> None:
        """Open the installed app and wait for the welcome window."""
        self.begin("open")
        self.administrator = self.machine.add_administrator()
        self.before = self.screen.observe()
        self.machine.open_app()
        self.require(lambda: self.shows(MICROPHONE.button), constants.OPENING_WAIT_IN_SECONDS,
                     "the welcome window never asked for the microphone")
        self.follow_running_copy()
        self.check()

    def allow_microphone(self) -> None:
        """Press the button of the window and answer the question macOS asks."""
        self.begin("microphone")
        self.press(MICROPHONE.button)
        self.require(lambda: bool(self.screen.read(constants.QUESTION_PROCESS)), constants.ANSWER_WAIT_IN_SECONDS,
                     "macOS never asked about the microphone")
        self.capture("question")
        if not self.screen.press(constants.QUESTION_PROCESS, constants.ALLOW_BUTTONS):
            raise JourneyEnded("the question of macOS had no button to allow the microphone")

        self.check()
        self.expect(lambda: self.shows(MICROPHONE.granted), "the window did not show the microphone as allowed")

    def allow_in_settings(self, permission: Permission) -> None:
        """Turn on one of the switches of System Settings, and let macOS open the app again when it asks to."""
        self.begin(permission.name)
        if not self.shows(permission.granted):
            self.press(permission.button)
            self.require(lambda: self.opens_settings() or self.shows(permission.granted),
                         constants.ANSWER_WAIT_IN_SECONDS, "System Settings did not open")
        if self.shows(permission.granted):
            self.notes.append(f"{self.step}: macOS already allowed it with an earlier permission")
            return

        self.turn_on(permission)
        self.expect(lambda: self.shows(permission.granted), f"the window did not show {permission.name} as allowed")
        self.check()
        self.machine.close_settings()
        self.machine.open_app()

    def opens_settings(self) -> bool:
        """Accept the question that leads to System Settings when macOS shows it, and tell whether they are open."""
        self.screen.press(constants.SETTINGS_QUESTION_PROCESS, constants.SETTINGS_QUESTION_BUTTONS)

        return constants.SETTINGS_PROCESS in self.screen.observe().window_owners

    def turn_on(self, permission: Permission) -> None:
        """Press the switch, or write the permission when this Mac does not let the switch move."""
        self.require(lambda: self.screen.press(constants.SETTINGS_PROCESS, (constants.SETTINGS_SWITCH,)),
                     constants.OPENING_WAIT_IN_SECONDS, "System Settings did not list Airflow")
        if self.waits_until(self.asks_for_password, constants.QUESTION_WAIT_IN_SECONDS):
            self.sign_change()
        self.capture("switch")
        if self.waits_until(lambda: self.accepts_reopening() or self.shows(permission.granted),
                            constants.ANSWER_WAIT_IN_SECONDS):
            return

        self.notes.append(f"{self.step}: the switch did not move, so the permission was written in the database")
        self.machine.allow(permission.service)
        if permission.is_applied_on_reopen:
            self.machine.quit_app()
            self.wait_for_end()
            self.machine.open_app()
            self.wait_for_new_copy()

    def sign_change(self) -> None:
        """Sign as the administrator of this run in the question of System Settings."""
        if self.administrator is None:
            return

        self.screen.sign(constants.SETTINGS_PROCESS, self.administrator)
        self.capture("password")
        self.screen.press(constants.SETTINGS_PROCESS, constants.SIGN_BUTTONS)

    def asks_for_password(self) -> bool:
        """Tell whether System Settings shows its password question."""
        names = {element.text for element in self.screen.read(constants.SETTINGS_PROCESS)}

        return not names.isdisjoint(constants.SIGN_BUTTONS)

    def accepts_reopening(self) -> bool:
        """Press Quit & Reopen when System Settings offers it, and wait for macOS to do both."""
        if not self.screen.press(constants.SETTINGS_PROCESS, constants.REOPEN_BUTTONS):
            return False

        self.wait_for_end()
        self.wait_for_new_copy()

        return True

    def wait_for_end(self) -> None:
        """Wait until the copy that was running is gone."""
        self.require(lambda: inspection.has_ended(self.baseline, self.screen.observe()),
                     constants.ANSWER_WAIT_IN_SECONDS, "Airflow did not quit when macOS asked it to")

    def wait_for_new_copy(self) -> None:
        """Wait until macOS opens the app again, and follow that copy from here."""
        self.require(lambda: bool(self.screen.observe().process_ids), constants.OPENING_WAIT_IN_SECONDS,
                     "Airflow did not open again after macOS quit it")
        self.follow_running_copy()

    def wait_for_engine(self) -> None:
        """Let the download finish and the core start, which happens with the window open or not."""
        self.begin("engine")
        self.require(self.has_engine, constants.INSTALL_WAIT_IN_SECONDS,
                     "the engine was not downloaded and started")
        self.watch_for_crash()
        self.capture("after")

    def has_engine(self) -> bool:
        """Tell whether the installed core runs, while the app is still alive."""
        self.fail_when_ended()

        return self.machine.is_core_running()

    def ask_core(self) -> None:
        """Close the app and talk to the installed core as the app does."""
        self.begin("core")
        self.machine.quit_app()
        answer = self.machine.ask_core()
        if answer != "ready":
            self.report(f"the installed core did not answer ready, it answered {answer}")

    def open_without_network(self) -> None:
        """Open the installed app again while its release cannot be reached."""
        self.begin("no-network")
        self.machine.set_network(is_reachable=False)
        try:
            self.machine.open_app()
            self.require(lambda: bool(self.screen.observe().process_ids), constants.OPENING_WAIT_IN_SECONDS,
                         "Airflow did not open without a connection")
            self.follow_running_copy()
            self.expect(self.machine.is_core_running, "the core did not start without a connection")
            self.check()
        finally:
            self.machine.set_network(is_reachable=True)

    def begin(self, step: str) -> None:
        """Name the step that the next checks and pictures belong to."""
        self.step = step
        print(f"step     {step}", flush=True)

    def follow_running_copy(self) -> None:
        """Take the copy that runs now as the one that must stay alive."""
        now = self.screen.observe()
        self.before = Observation(now.process_ids, self.baseline.crash_reports, now.window_owners,
                                  now.active_application)

    @property
    def baseline(self) -> Observation:
        """The copy to follow and the crash reports that were there before."""
        if self.before is None:
            raise JourneyEnded("the journey has not opened Airflow yet")
        return self.before

    def check(self) -> None:
        """Check that the app is alive, left no crash report and shows its window first."""
        self.watch_for_crash()
        self.expect(lambda: inspection.describe_window(self.screen.observe()) is None, "")
        self.capture("after")
        now = self.screen.observe()
        problem = inspection.describe_window(now)
        if problem:
            self.report(problem)
        elif now.active_application != constants.APP_NAME:
            self.notes.append(f"{self.step}: the window was in front, but the active app was {now.active_application}")

    def watch_for_crash(self) -> None:
        """Watch the app for some seconds, because an answer of macOS arrives late."""
        end = self.machine.read_clock() + constants.CRASH_WATCH_IN_SECONDS
        while self.machine.read_clock() < end:
            self.fail_when_ended()
            self.machine.wait(constants.POLL_IN_SECONDS)

    def fail_when_ended(self) -> None:
        """End the journey with the reason macOS wrote when the app is gone."""
        now = self.screen.observe()
        if not inspection.has_ended(self.baseline, now) and not inspection.new_crash_reports(self.baseline, now):
            return

        self.waits_until(lambda: bool(inspection.new_crash_reports(self.baseline, self.screen.observe())),
                         constants.CRASH_REPORT_WAIT_IN_SECONDS)
        reports = inspection.new_crash_reports(self.baseline, self.screen.observe())
        reason = self.machine.explain_crash(reports[0]) if reports else "macOS left no crash report"
        raise JourneyEnded(f"Airflow closed by itself: {reason}")

    def press(self, identifier: str) -> None:
        """Press a control of the welcome window, waiting for it to be there."""
        if not self.waits_until(lambda: self.screen.press(constants.APP_NAME, (identifier,)),
                                constants.ANSWER_WAIT_IN_SECONDS):
            raise JourneyEnded(f"the welcome window had no button {identifier}")

    def shows(self, wanted: str) -> bool:
        """Tell whether the welcome window has a control with this identifier or text."""
        return any(wanted in (element.identifier, element.text) for element in self.screen.read(constants.APP_NAME))

    def expect(self, is_true: Callable[[], bool], sentence: str) -> None:
        """Report a sentence when something does not come true in time, and go on."""
        if not self.waits_until(is_true, constants.WINDOW_WAIT_IN_SECONDS) and sentence:
            self.report(sentence)

    def require(self, is_true: Callable[[], bool], seconds: float, sentence: str) -> None:
        """End the journey with a sentence when something does not come true in time."""
        if not self.waits_until(is_true, seconds):
            raise JourneyEnded(sentence)

    def waits_until(self, is_true: Callable[[], bool], seconds: float) -> bool:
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
        """Add a problem of the step in course."""
        self.findings.append(Finding(self.step, sentence))
        print(f"problem  {self.step}: {sentence}", flush=True)

    def capture(self, moment: str) -> None:
        """Keep a numbered picture of the step in course."""
        self.count += 1
        self.screen.capture(f"{self.count:02d}-{self.step}-{moment}")
