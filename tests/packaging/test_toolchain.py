import re
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest
import yaml

from tools.packaging import toolchain

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
PINNED = toolchain.Xcode(version="26.5", build="17F42", sdk="26.5")


class FakeXcode:
    def __init__(self, build: str = "17F42", sdk: str = "26.5", minimum: str = "14.0",
                 libraries: str = "\t/usr/lib/swift/libswiftCore.dylib (weak)\n") -> None:
        self.answers = {
            "-version": f"Xcode 26.5\nBuild version {build}\n",
            "--show-sdk-version": f"{sdk}\n",
            "-show-build": f" platform MACOS\n    minos {minimum}\n      sdk {sdk}\n  version 1267.0\n",
            "-L": libraries,
        }
        self.environments: list[dict[str, str] | None] = []

    def __call__(self, command: Sequence[str], **options: object) -> subprocess.CompletedProcess[str]:
        self.environments.append(options["env"])
        answer = next(self.answers[word] for word in command if word in self.answers)
        return subprocess.CompletedProcess(list(command), 0, answer, "")


def _install(applications: Path, version: str) -> Path:
    directory = applications / f"Xcode_{version}.app" / "Contents" / "Developer"
    directory.mkdir(parents=True)
    return directory


def _workflow_environment(folder: Path) -> dict[str, str]:
    return {toolchain.ENVIRONMENT_FILE: str(folder / "env"), toolchain.OUTPUT_FILE: str(folder / "output")}


def _jobs(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text())["jobs"]


def _swift_runs() -> list[dict[str, str]]:
    return _jobs("swift.yml")["test"]["strategy"]["matrix"]["include"]


def test_the_pinned_xcode_is_chosen_for_the_next_steps(tmp_path: Path) -> None:
    directory = _install(tmp_path, "26.5")
    _install(tmp_path, "26.6")
    xcode = FakeXcode()

    toolchain.select(PINNED, _workflow_environment(tmp_path), tmp_path, xcode)

    assert (tmp_path / "env").read_text() == f"DEVELOPER_DIR={directory}\n"
    assert (tmp_path / "output").read_text() == "id=xcode-26.5-17F42-sdk-26.5\n"
    assert all(environment["DEVELOPER_DIR"] == str(directory) for environment in xcode.environments)


def test_a_machine_without_the_pinned_xcode_is_refused(tmp_path: Path) -> None:
    _install(tmp_path, "26.6")

    with pytest.raises(toolchain.ToolchainError, match=r"26\.5 is not on this machine .*Xcode_26\.6\.app"):
        toolchain.select(PINNED, _workflow_environment(tmp_path), tmp_path, FakeXcode())


@pytest.mark.parametrize("changed", [FakeXcode(build="17F99"), FakeXcode(sdk="26.6")])
def test_another_build_or_sdk_under_the_same_name_is_refused(tmp_path: Path, changed: FakeXcode) -> None:
    _install(tmp_path, "26.5")

    with pytest.raises(toolchain.ToolchainError, match="expected xcode-26.5-17F42-sdk-26.5"):
        toolchain.select(PINNED, _workflow_environment(tmp_path), tmp_path, changed)

    assert not (tmp_path / "env").exists()


def test_an_executable_with_the_pinned_sdk_has_no_problems() -> None:
    assert toolchain.built_problems(Path("Airflow"), PINNED, "14.0", FakeXcode()) == []


@pytest.mark.parametrize(
    ("built", "problem"),
    [
        (FakeXcode(sdk="15.5"), "was not built with the macOS 26.5 SDK"),
        (FakeXcode(minimum="26.0"), "does not open on macOS 14.0"),
        (FakeXcode(libraries="\t@rpath/libswiftCompatibilitySpan.dylib (weak)\n"), "libswiftCompatibilitySpan.dylib"),
    ],
)
def test_an_executable_that_would_not_behave_as_tried_is_refused(built: FakeXcode, problem: str) -> None:
    problems = toolchain.built_problems(Path("Airflow"), PINNED, "14.0", built)

    assert len(problems) == 1 and problem in problems[0]


def test_the_minimum_system_is_the_one_the_app_declares() -> None:
    minimum = toolchain.read_minimum_system()
    script = (ROOT / "clients/macos/scripts/build-app.sh").read_text()
    package = (ROOT / "clients/macos/Package.swift").read_text()

    assert f"<key>LSMinimumSystemVersion</key><string>{minimum}</string>" in script
    assert re.search(r"platforms: \[\.macOS\(\.v(\d+)\)\]", package)[1] == minimum.split(".")[0]


def test_the_app_is_built_and_tested_with_the_same_xcode() -> None:
    app = _jobs("release.yml")["app"]
    commands = [step.get("run", "") for step in app["steps"]]
    released = {run["mode"]: run["runner"] for run in _swift_runs() if run["xcode"] == "release"}

    assert released == dict.fromkeys(
        ("production-tests", "development-tests", "production-release"), app["runs-on"])
    choosing = commands.index("python3 tools/packaging/toolchain.py --kind release")
    building = next(index for index, command in enumerate(commands) if "build_dmg.py" in command)
    checking = next(index for index, command in enumerate(commands) if "toolchain.py --built" in command)
    assert choosing < building < checking


def test_the_tests_also_run_with_the_older_xcode() -> None:
    older = [run for run in _swift_runs() if run["xcode"] == "older"]

    assert [(run["mode"], run["runner"]) for run in older] == [("older-sdk-tests", "macos-15")]
    assert toolchain.read_pin("older").sdk.startswith("15.")


def test_a_swift_step_never_comes_before_the_choice_of_xcode() -> None:
    steps = _jobs("swift.yml")["test"]["steps"]
    chosen = next(index for index, step in enumerate(steps) if step.get("id") == "toolchain")

    assert not any("swift " in step.get("run", "") for step in steps[:chosen])
    assert steps[chosen]["run"] == 'python3 tools/packaging/toolchain.py --kind "$XCODE_KIND"'
