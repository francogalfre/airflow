from collections.abc import Mapping
from dataclasses import dataclass

from benchmark.arena.enums import Category


@dataclass(frozen=True)
class Task:
    id: str
    code: str
    name: str
    category: Category
    edition: str = "classic"
    rounds: int = 5
    needs_sound: bool = True


@dataclass(frozen=True)
class Run:
    task: str
    score: int
    is_complete: bool


@dataclass(frozen=True)
class Column:
    name: str
    scores: Mapping[str, float]
    counts: Mapping[str, int]
    incomplete: Mapping[str, int]
