import os
from pathlib import Path

import yaml

from tools.packaging import build_runtime

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/release.yml"
LOCK = '[[package]]\nname = "airflow"\nversion = "{}"\n\n[[package]]\nname = "numpy"\nversion = "{}"\n'


def _key(lock: str) -> str:
    def read_text(path: str) -> str:
        return lock if os.path.basename(path) == build_runtime.LOCK_FILE else "same"

    return build_runtime.runtime_key("3.12.11", ("torch",), read_text=read_text)


def test_a_new_version_of_the_project_is_the_same_runtime() -> None:
    assert _key(LOCK.format("0.2.0", "2.0")) == _key(LOCK.format("0.2.1", "2.0"))
    assert _key(LOCK.format("0.2.0", "2.0")) != _key(LOCK.format("0.2.0", "2.1"))


def test_the_version_is_left_out_of_the_real_lock_file() -> None:
    lock = Path(build_runtime.ROOT, build_runtime.LOCK_FILE).read_text(encoding="utf-8")
    line = lock[lock.index('name = "airflow"\nversion = "'):].split("\n")[1]

    assert _key(lock) == _key(lock.replace(f'name = "airflow"\n{line}', 'name = "airflow"\nversion = "9.9.9"'))


def test_the_runtime_of_the_last_release_is_not_signed_again_when_it_is_the_same() -> None:
    engine = yaml.safe_load(WORKFLOW.read_text())["jobs"]["engine"]
    steps = {step.get("name"): step for step in engine["steps"]}
    published = steps["Take the signed runtime of the last release when nothing in it changed"]
    made = ("Restore the unsigned runtime", "Build the unsigned runtime", "Save the unsigned runtime",
            "Sign and archive the runtime")

    assert "runtime-${KEY}-macos-arm64.tar.xz" in published["run"]
    assert all("steps.published.outputs.reused != 'true'" in steps[name]["if"] for name in made)
