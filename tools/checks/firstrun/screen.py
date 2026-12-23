from __future__ import annotations

import json
from pathlib import Path

from tools.checks.firstrun import constants
from tools.checks.firstrun.commands import attempt_command
from tools.checks.firstrun.crashes import list_crash_reports
from tools.checks.firstrun.schema import Account, Element, Folders, Observation

SCRIPT = Path(__file__).with_name("screen.js")
SYSTEM_PERMISSIONS = "/Library/Application Support/com.apple.TCC/TCC.db"
PERMISSIONS_QUERY = f"SELECT service, auth_value FROM access WHERE client = '{constants.BUNDLE_IDENTIFIER}'"


class HostedScreen:
    def __init__(self, folders: Folders) -> None:
        self.folders = folders

    def observe(self) -> Observation:
        """Read the running copies, the crash reports and the windows from front to back."""
        answer = attempt_command(["osascript", "-l", "JavaScript", str(SCRIPT), "observe"])
        shown = json.loads(answer) if answer else {"windows": [], "active": ""}
        reports = list_crash_reports(self.folders.crash_reports)

        return Observation(running_copies(), reports, tuple(shown["windows"]), shown["active"])

    def read(self, process: str) -> tuple[Element, ...]:
        """Read the controls and texts in the windows of a process."""
        answer = attempt_command(["osascript", "-l", "JavaScript", str(SCRIPT), "read", process])

        return tuple(Element(**element) for element in json.loads(answer)) if answer else ()

    def press(self, process: str, names: tuple[str, ...]) -> bool:
        """Press the first control with one of these identifiers or names."""
        answer = attempt_command(["osascript", "-l", "JavaScript", str(SCRIPT), "press", process, *names])

        return bool(answer) and json.loads(answer) is True

    def sign(self, process: str, account: Account) -> None:
        """Type an account and its password in the question that a process shows."""
        attempt_command(["osascript", "-l", "JavaScript", str(SCRIPT), "sign", process, account.name, account.password])

    def capture(self, name: str) -> None:
        """Keep a picture of the whole screen with the evidence."""
        attempt_command(["screencapture", "-x", str(self.folders.evidence / f"{name}.png")])
        (self.folders.evidence / f"{name}.txt").write_text(self.describe(), encoding="utf-8")

    def describe(self) -> str:
        """Write down what a picture does not show: the controls, the saved choices and the permissions."""
        permissions = [attempt_command(["sudo", "sqlite3", database, PERMISSIONS_QUERY]) or ""
                       for database in (SYSTEM_PERMISSIONS, str(Path.home() / SYSTEM_PERMISSIONS.lstrip("/")))]
        choices = attempt_command(["defaults", "export", constants.BUNDLE_IDENTIFIER, "-"]) or ""
        texts = [str(element) for element in self.read(constants.APP_NAME) if element.identifier or element.text]

        return "\n".join([str(self.observe()), *permissions, choices, *texts]) + "\n"


def running_copies() -> tuple[int, ...]:
    """List the processes of the installed app."""
    answer = attempt_command(["ps", "-axo", "pid=,comm="]) or ""
    executable = f"{constants.APP_PATH}/Contents/MacOS/{constants.APP_NAME}"
    rows = (line.strip().partition(" ") for line in answer.splitlines())

    return tuple(int(number) for number, _, command in rows if command.strip() == executable)
