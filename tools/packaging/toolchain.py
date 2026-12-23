from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

PINS = Path(__file__).with_name("toolchain.json")
APPLICATIONS = Path("/Applications")
XCRUN = "/usr/bin/xcrun"
XCODEBUILD = "/usr/bin/xcodebuild"
DEVELOPER_DIRECTORY = "DEVELOPER_DIR"
ENVIRONMENT_FILE = "GITHUB_ENV"
OUTPUT_FILE = "GITHUB_OUTPUT"
Runner = Callable[..., subprocess.CompletedProcess[str]]


class ToolchainError(RuntimeError):
    pass


@dataclass(frozen=True)
class Xcode:
    version: str
    build: str
    sdk: str

    @property
    def identity(self) -> str:
        """The name of this Xcode in the key of a build cache."""
        return f"xcode-{self.version}-{self.build}-sdk-{self.sdk}"


def read_pin(kind: str, pins: Path = PINS) -> Xcode:
    """Read the Xcode that a kind of build must use."""
    return Xcode(**json.loads(pins.read_text(encoding="utf-8"))["xcodes"][kind])


def read_minimum_system(pins: Path = PINS) -> str:
    """Read the oldest macOS the app opens on."""
    return json.loads(pins.read_text(encoding="utf-8"))["minimum_system"]


def developer_directory(xcode: Xcode, applications: Path = APPLICATIONS) -> Path:
    """Find the pinned Xcode by its own name, never the default one of the machine.

    Raises:
        ToolchainError: This machine does not have it.
    """
    directory = applications / f"Xcode_{xcode.version}.app" / "Contents" / "Developer"
    if directory.is_dir():
        return directory

    installed = ", ".join(sorted(path.name for path in applications.glob("Xcode*.app"))) or "none"
    raise ToolchainError(f"Xcode {xcode.version} is not on this machine (installed: {installed}). "
                         f"Choose another one in tools/packaging/{PINS.name} and try the app with it.")


def installed_xcode(directory: Path, runner: Runner = subprocess.run) -> Xcode:
    """Ask an Xcode for its version, its build and its macOS SDK."""
    environment = {**os.environ, DEVELOPER_DIRECTORY: str(directory)}
    versions = command_output([XCODEBUILD, "-version"], runner, environment)
    sdk = command_output([XCRUN, "--sdk", "macosx", "--show-sdk-version"], runner, environment)
    found = re.search(r"^Xcode (\S+)\s+Build version (\S+)", versions)
    if found is None:
        raise ToolchainError(f"xcodebuild gave no version: {versions.strip()!r}")

    return Xcode(version=found[1], build=found[2], sdk=sdk.strip())


def built_problems(executable: Path, xcode: Xcode, minimum_system: str,
                   runner: Runner = subprocess.run) -> list[str]:
    """Whether a built executable records the pinned SDK and still opens on the oldest macOS."""
    load_commands = command_output([XCRUN, "vtool", "-show-build", str(executable)], runner)
    libraries = command_output([XCRUN, "otool", "-L", str(executable)], runner)
    problems = []
    if build_versions(load_commands, "sdk") != {xcode.sdk}:
        problems.append(f"{executable.name} was not built with the macOS {xcode.sdk} SDK")
    if build_versions(load_commands, "minos") != {minimum_system}:
        problems.append(f"{executable.name} does not open on macOS {minimum_system}")
    problems.extend(f"{executable.name} needs {library}, which the app does not carry"
                    for library in re.findall(r"@rpath/libswift\S+", libraries))

    return problems


def build_versions(load_commands: str, field: str) -> set[str]:
    """Collect the value of a field of the build version in every architecture."""
    return set(re.findall(rf"^\s*{field} (\S+)$", load_commands, re.MULTILINE))


def command_output(command: Sequence[str], runner: Runner,
                   environment: Mapping[str, str] | None = None) -> str:
    """Run a command and return what it printed."""
    result = runner(list(command), capture_output=True, text=True, env=environment)
    if result.returncode != 0:
        raise ToolchainError(f"{' '.join(command)} failed: {result.stderr.strip()}")

    return result.stdout


def select(xcode: Xcode, environment: Mapping[str, str], applications: Path = APPLICATIONS,
           runner: Runner = subprocess.run) -> None:
    """Make the pinned Xcode the one of the next workflow steps, after checking what it is."""
    directory = developer_directory(xcode, applications)
    installed = installed_xcode(directory, runner)
    if installed != xcode:
        raise ToolchainError(f"expected {xcode.identity} and found {installed.identity}")

    append_line(environment[ENVIRONMENT_FILE], f"{DEVELOPER_DIRECTORY}={directory}")
    append_line(environment[OUTPUT_FILE], f"id={xcode.identity}")


def append_line(path: str, line: str) -> None:
    """Add a line to a file that GitHub Actions reads after the step."""
    with open(path, "a", encoding="utf-8") as file:
        file.write(f"{line}\n")


def main(argv: Sequence[str] | None = None) -> int:
    """Choose the pinned Xcode, or check an executable that was built with it."""
    parser = argparse.ArgumentParser(description="Choose and check the Xcode that builds the app.")
    parser.add_argument("--kind", choices=("release", "older"), default="release")
    parser.add_argument("--built", type=Path, help="check this executable instead of choosing an Xcode")
    options = parser.parse_args(argv)
    xcode = read_pin(options.kind)
    try:
        if options.built is None:
            select(xcode, os.environ)
            problems = []
        else:
            problems = built_problems(options.built, xcode, read_minimum_system())
    except ToolchainError as error:
        problems = [str(error)]

    for problem in problems:
        print(f"::error::{problem}", file=sys.stderr)
    if not problems:
        print(xcode.identity)

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
