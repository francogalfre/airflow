from __future__ import annotations

from dataclasses import dataclass

from tests.support.firstrun_fakes import FakeMac
from tools.checks.firstrun import constants
from tools.checks.firstrun.commands import CommandFailed


@dataclass
class ClosesOnPress(FakeMac):
    """The app dies as soon as the button of one permission is pressed."""

    closing_button: str = ""

    def press(self, process: str, names: tuple[str, ...]) -> bool:
        is_pressed = super().press(process, names)
        if names == (self.closing_button,):
            self.close_by_itself()
        return is_pressed


@dataclass
class LosesWindowWithSettings(FakeMac):
    """The welcome window never returns after System Settings close, until the app is opened again."""

    is_window_lost: bool = False

    def close_settings(self) -> None:
        super().close_settings()
        self.is_window_lost = True

    def open_app(self) -> None:
        super().open_app()
        self.is_window_lost = False

    def has_window(self) -> bool:
        return super().has_window() and not self.is_window_lost


@dataclass
class AnswersSecondPress(FakeMac):
    """The first press of Input Monitoring shows nothing, as when macOS has already answered."""

    presses: int = 0
    silent_presses: int = 1

    def press_in_window(self, names: tuple[str, ...]) -> None:
        self.presses += "permission.inputMonitoring.allow" in names
        if "permission.inputMonitoring.allow" not in names or self.presses > self.silent_presses:
            super().press_in_window(names)


class IsNotListed(FakeMac):
    def press_in_settings(self, names: tuple[str, ...]) -> bool:
        return names != (constants.SETTINGS_SWITCH,) and super().press_in_settings(names)


class IgnoresQuit(FakeMac):
    def quit_app(self) -> None:
        """Stay open."""


class HasBrokenNetworkCommand(FakeMac):
    def set_network(self, *, is_reachable: bool) -> None:
        raise CommandFailed("sudo sed failed: ")


class HasNoEngine(FakeMac):
    def is_core_running(self) -> bool:
        return False


class HasNoCoreWithoutNetwork(FakeMac):
    def is_core_running(self) -> bool:
        return super().is_core_running() and self.is_network_reachable


class ClosesDuringDownload(FakeMac):
    def is_core_running(self) -> bool:
        self.close_by_itself()
        return False


class LeavesReportWhileAlive(FakeMac):
    def answer_question(self) -> bool:
        self.reports.add("Airflow-1.ips")
        return super().answer_question()


class ForgetsMicrophone(FakeMac):
    def answer_question(self) -> bool:
        self.is_question_open = False
        return True


class ForgetsPermissionWhenReopened(FakeMac):
    def reopen_when_offered(self) -> bool:
        is_reopened = super().reopen_when_offered()
        if is_reopened and self.asked == "kTCCServiceScreenCapture":
            self.granted.discard(self.asked)
        return is_reopened


@dataclass
class QuitsSlowly(FakeMac):
    """The old copy stays for some seconds after Quit & Reopen, before macOS opens the new one."""

    reopens_at: float | None = None

    def press_in_settings(self, names: tuple[str, ...]) -> bool:
        if names != constants.REOPEN_BUTTONS or not self.is_reopening_offered:
            return super().press_in_settings(names)
        self.is_reopening_offered = False
        self.reopens_at = self.clock + 5
        return True

    def wait(self, seconds: float) -> None:
        super().wait(seconds)
        if self.reopens_at is not None and self.clock >= self.reopens_at:
            self.reopens_at = None
            self.quit_app()
            self.open_app()
