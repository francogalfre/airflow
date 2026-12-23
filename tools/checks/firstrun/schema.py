from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Element:
    identifier: str
    text: str


@dataclass(frozen=True)
class Observation:
    process_ids: tuple[int, ...]
    crash_reports: frozenset[str]
    window_owners: tuple[str, ...]
    active_application: str


@dataclass(frozen=True)
class Finding:
    step: str
    sentence: str


@dataclass(frozen=True)
class Permission:
    name: str
    button: str
    granted: str
    service: str
    is_followed_by_question: bool


@dataclass(frozen=True)
class Account:
    name: str
    password: str


class JourneyEnded(Exception):
    pass


class Screen(Protocol):
    def observe(self) -> Observation: ...

    def read(self, process: str) -> tuple[Element, ...]: ...

    def press(self, process: str, names: tuple[str, ...]) -> bool: ...

    def sign(self, process: str, account: Account) -> None: ...

    def capture(self, name: str) -> None: ...


class Machine(Protocol):
    def open_app(self) -> None: ...

    def quit_app(self) -> None: ...

    def add_administrator(self) -> Account: ...

    def close_settings(self) -> None: ...

    def allow(self, service: str) -> None: ...

    def is_core_running(self) -> bool: ...

    def ask_core(self) -> str: ...

    def set_network(self, *, is_reachable: bool) -> None: ...

    def explain_crash(self, name: str) -> str: ...

    def read_clock(self) -> float: ...

    def wait(self, seconds: float) -> None: ...


class Runner(Protocol):
    def __call__(self, command: list[str], *, timeout_in_seconds: float = 60.0) -> str: ...


@dataclass(frozen=True)
class Folders:
    evidence: Path
    crash_reports: Path
    support: Path
