from __future__ import annotations

from dataclasses import dataclass, field

from tools.checks.firstrun import constants
from tools.checks.firstrun.journey import MICROPHONE, SETTINGS_PERMISSIONS
from tools.checks.firstrun.schema import Account, Element, Observation

PERMISSIONS = (MICROPHONE, *SETTINGS_PERMISSIONS)
REOPENING_SERVICES = {permission.service for permission in SETTINGS_PERMISSIONS if permission.is_followed_by_question}


@dataclass
class FakeMac:
    """A Mac with the app installed, whose flaws each test turns on."""

    closes_when_answered: bool = False
    stays_behind_settings: bool = False
    forgets_to_open_again: bool = False
    forgets_the_window: bool = False
    has_locked_switches: bool = False
    active_application: str = constants.APP_NAME
    core_answer: str = "ready"
    process: int = 0
    launches: int = 0
    clock: float = 0.0
    is_question_open: bool = False
    is_settings_open: bool = False
    is_settings_in_front: bool = False
    asks_before_settings: bool = False
    comes_late: str = ""
    is_settings_question_open: bool = False
    asked: str = ""
    asks_for_password: bool = False
    is_password_question_open: bool = False
    signed_by: list[str] = field(default_factory=list)
    is_reopening_offered: bool = False
    is_network_reachable: bool = True
    reports: set[str] = field(default_factory=set)
    granted: set[str] = field(default_factory=set)
    pictures: list[str] = field(default_factory=list)
    network_changes: list[bool] = field(default_factory=list)

    def observe(self) -> Observation:
        owners = [constants.APP_NAME] if self.has_window() else []
        if self.is_settings_open:
            owners.insert(0 if self.is_settings_in_front else len(owners), constants.SETTINGS_PROCESS)

        return Observation((self.process,) if self.process else (), frozenset(self.reports), tuple(owners),
                           self.active_application)

    def read(self, process: str) -> tuple[Element, ...]:
        if process == constants.QUESTION_PROCESS:
            return (Element("", "Allow"),) if self.is_question_open else ()
        if process == constants.SETTINGS_PROCESS:
            return tuple(Element("", name) for name in constants.SIGN_BUTTONS if self.is_password_question_open)
        if not self.has_window():
            return ()

        rows = [permission.granted if permission.service in self.granted else permission.button
                for permission in PERMISSIONS]
        return tuple(Element(row, "") for row in rows)

    def has_window(self) -> bool:
        return bool(self.process) and not (self.forgets_the_window and self.launches > 1)

    def press(self, process: str, names: tuple[str, ...]) -> bool:
        if process == constants.QUESTION_PROCESS:
            return self.answer_question()

        if process == constants.SETTINGS_QUESTION_PROCESS:
            return self.accept_settings_question()
        if process == constants.SETTINGS_PROCESS:
            return self.press_in_settings(names)
        if process == constants.APP_NAME:
            self.press_in_window(names)
        return process == constants.APP_NAME and self.has_window()

    def accept_settings_question(self) -> bool:
        if not self.is_settings_question_open:
            return False
        self.is_settings_question_open = False
        self.open_settings()
        return True

    def open_settings(self) -> None:
        self.is_settings_open = True
        self.is_settings_in_front = True

    def press_in_window(self, names: tuple[str, ...]) -> None:
        if names == (MICROPHONE.button,):
            self.is_question_open = True
            return
        self.asked = next(permission.service for permission in PERMISSIONS if permission.button in names)
        if self.asked == self.comes_late:
            self.granted.add(self.asked)
            return

        self.is_settings_question_open = self.asks_before_settings
        if not self.asks_before_settings:
            self.open_settings()

    def press_in_settings(self, names: tuple[str, ...]) -> bool:
        if names == constants.REOPEN_BUTTONS:
            return self.reopen_when_offered()
        if self.asks_for_password and names == (constants.SETTINGS_SWITCH,):
            self.is_password_question_open = True
            return True
        self.is_password_question_open = False
        if not self.has_locked_switches:
            self.allow(self.asked)
            self.is_reopening_offered = self.asked in REOPENING_SERVICES
        return True

    def reopen_when_offered(self) -> bool:
        if not self.is_reopening_offered:
            return False
        self.is_reopening_offered = False
        self.quit_app()
        self.open_app()
        return True

    def answer_question(self) -> bool:
        self.is_question_open = False
        if self.closes_when_answered:
            self.close_by_itself()
        self.granted.add(MICROPHONE.service)
        return True

    def close_by_itself(self) -> None:
        self.process = 0
        self.reports.add("Airflow-1.ips")

    def capture(self, name: str) -> None:
        self.pictures.append(name)

    def open_app(self) -> None:
        if self.process or (self.forgets_to_open_again and self.launches):
            return
        self.launches += 1
        self.process = 100 + self.launches

    def quit_app(self) -> None:
        self.process = 0

    def add_administrator(self) -> Account:
        return Account("firstrun", "secret")

    def sign(self, process: str, account: Account) -> None:
        self.signed_by.append(account.name)

    def close_settings(self) -> None:
        self.is_settings_open = False

    def allow(self, service: str) -> None:
        self.granted.add(service)
        self.is_settings_in_front = self.stays_behind_settings or service in REOPENING_SERVICES

    def is_core_running(self) -> bool:
        return bool(self.process)

    def ask_core(self) -> str:
        return self.core_answer

    def set_network(self, *, is_reachable: bool) -> None:
        self.is_network_reachable = is_reachable
        self.network_changes.append(is_reachable)

    def explain_crash(self, name: str) -> str:
        return f"the reason in {name}"

    def read_clock(self) -> float:
        return self.clock

    def wait(self, seconds: float) -> None:
        self.clock += seconds
