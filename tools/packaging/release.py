from __future__ import annotations

import os
import re
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACKAGING = os.path.join(ROOT, "tools", "packaging")
PYPROJECT = os.path.join(ROOT, "pyproject.toml")
RUNTIME_EXCLUDES = ("torch",)
OWN_VERSION = re.compile(r'(?<=\[\[package\]\]\nname = "airflow"\nversion = ")[^"]*')


def release_version() -> str:
    """The one version the product carries, read from `pyproject.toml`."""
    with open(PYPROJECT, "rb") as file:
        return str(tomllib.load(file)["project"]["version"])


def lock_without_own_version(lock: str) -> str:
    """The lock file as every release has it: a new version number of the project changes no package."""
    return OWN_VERSION.sub("", lock, count=1)
