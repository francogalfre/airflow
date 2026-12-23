from __future__ import annotations

import secrets
import time
from pathlib import Path

from tools.checks.firstrun import constants, core
from tools.checks.firstrun.commands import attempt_command, run_command
from tools.checks.firstrun.crashes import explain_crash
from tools.checks.firstrun.schema import Account, Folders

SYSTEM_PERMISSIONS = "/Library/Application Support/com.apple.TCC/TCC.db"
ALLOW_STATEMENT = (
    "INSERT INTO access (service, client, client_type, auth_value, auth_reason, auth_version,"
    " indirect_object_identifier, flags) VALUES ('{service}', '{client}', 0, 2, 4, 1, 'UNUSED', 0)"
    " ON CONFLICT (service, client, client_type, indirect_object_identifier) DO UPDATE SET auth_value = 2"
)
ANNOUNCEMENT = (
    'ObjC.import("Foundation"); $.NSDistributedNotificationCenter.defaultCenter'
    '.postNotificationNameObjectUserInfoDeliverImmediately("com.apple.accessibility.api", $(), $(), true); ""'
)
HOSTS_FILE = "/etc/hosts"
RELEASE_HOSTS = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")
ADMINISTRATOR = "firstrun"
BLOCK_MARK = "airflow-first-run"


class HostedMachine:
    def __init__(self, folders: Folders) -> None:
        self.folders = folders

    def open_app(self) -> None:
        """Open the installed app through macOS, as a double click does."""
        attempt_command(["open", constants.APP_PATH])

    def quit_app(self) -> None:
        """Ask the app to quit with the event System Settings and the Dock send."""
        attempt_command(["osascript", "-e", f'tell application id "{constants.BUNDLE_IDENTIFIER}" to quit'])

    def add_administrator(self) -> Account:
        """Add an administrator to this throwaway Mac, to sign what System Settings asks a person to sign."""
        account = Account(ADMINISTRATOR, secrets.token_hex(8))
        run_command(["sudo", "sysadminctl", "-addUser", account.name, "-password", account.password, "-admin"])

        return account

    def close_settings(self) -> None:
        """Quit System Settings so that it covers nothing in the next step."""
        attempt_command(["osascript", "-e", f'tell application "{constants.SETTINGS_PROCESS}" to quit'])

    def allow(self, service: str) -> None:
        """Turn a permission on in the database of macOS, which these throwaway Macs leave writable."""
        statement = ALLOW_STATEMENT.format(service=service, client=constants.BUNDLE_IDENTIFIER)
        run_command(["sudo", "sqlite3", SYSTEM_PERMISSIONS, statement])
        run_command(["osascript", "-l", "JavaScript", "-e", ANNOUNCEMENT])

    def is_core_running(self) -> bool:
        """Tell whether the installed core is running."""
        return constants.CORE_COMMAND in (attempt_command(["ps", "-axo", "command="]) or "")

    def ask_core(self) -> str:
        """Start the installed core, greet it as the app does and name its first answer."""
        return core.ask(self.folders.support)

    def set_network(self, *, is_reachable: bool) -> None:
        """Send the names of the release to nowhere, or give them back, and leave the runner connected."""
        run_command(["sudo", "sed", "-i", "", f"/{BLOCK_MARK}/d", HOSTS_FILE])
        if not is_reachable:
            line = f"127.0.0.1 {' '.join(RELEASE_HOSTS)} # {BLOCK_MARK}"
            run_command(["sudo", "sh", "-c", 'printf "%s\\n" "$1" >> "$2"', "sh", line, HOSTS_FILE])
        run_command(["sudo", "dscacheutil", "-flushcache"])
        attempt_command(["sudo", "killall", "-HUP", "mDNSResponder"])

    def explain_crash(self, name: str) -> str:
        """Read one crash report and say in a few words what it blames."""
        return explain_crash((self.folders.crash_reports / name).read_text(encoding="utf-8"))

    def read_clock(self) -> float:
        """Read a clock that never goes back, in seconds."""
        return time.monotonic()

    def wait(self, seconds: float) -> None:
        """Let the Mac go on for some seconds."""
        time.sleep(seconds)


def install(image: Path, folder: Path) -> None:
    """Copy the app out of a disk image into the Applications folder, as a person drags it."""
    folder.mkdir(parents=True, exist_ok=True)
    run_command(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(folder), str(image)])
    run_command(["ditto", str(folder / Path(constants.APP_PATH).name), constants.APP_PATH])
    attempt_command(["hdiutil", "detach", str(folder)])
