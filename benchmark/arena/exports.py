import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from benchmark.arena.catalog import CUPS, TASKS_BY_ID
from benchmark.arena.schema import Run, Task

SERIES_SETTINGS = {"version": "0.5", "lang": "en", "role": "agent", "mode": "ladder", "seed": "live-01",
                   "initialLevel": 1}
CUPS_GAME = "A1-cups"
CUPS_SETTINGS = {"version": "A1-cups v1.1", "mode": "ladder", "seedBase": "A1-official-v1"}
HIGHEST_SCORE = 1000


def read_run(path: Path) -> Run:
    """Read the log that the arena saves at the end of a task.

    Args:
        path: The saved file, as the page named it.

    Returns:
        The score of the run and whether it reached the last level.

    Raises:
        ValueError: If the file is not such a log, was played with other settings than the official
            ones, or its score does not follow from its rounds.
    """
    try:
        log = json.loads(path.read_text(encoding="utf-8"))
        return _parse_cups(log) if log.get("game") == CUPS_GAME else _parse_series(log)
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError(f"{path}: not a log of a whole task ({error!r})") from error
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def _parse_series(log: Mapping[str, Any]) -> Run:
    task = TASKS_BY_ID.get(log["id"])
    if task is None:
        raise ValueError(f"unknown task {log['id']!r}")

    _require_settings(log, {**SERIES_SETTINGS, "edition": task.edition})
    scores = [_score(played["score"]) for played in log["rounds"] if not played["voided"]]
    _require_levels(log["rounds"], task)
    average = _round_half_up(sum(scores) / len(scores)) if scores else None
    if average != log["average"]:
        raise ValueError(f"its average is {log['average']} and its rounds give {average}")

    is_complete = log["complete"] is True and len(scores) == task.rounds
    return Run(task.id, average or 0, is_complete)


def _parse_cups(log: Mapping[str, Any]) -> Run:
    _require_settings(log, CUPS_SETTINGS)
    _require_settings(log["player"], {"type": "agent"})

    score = _score(sum(_score(played["points"]) for played in log["rounds"]))
    if score != log["score"]:
        raise ValueError(f"its score is {log['score']} and its rounds give {score}")

    was_voided = any(played["outcome"] == "void" for played in log["rounds"])
    return Run(CUPS, score, len(log["rounds"]) == TASKS_BY_ID[CUPS].rounds and not was_voided)


def _require_settings(log: Mapping[str, Any], expected: Mapping[str, object]) -> None:
    for name, setting in expected.items():
        if log[name] != setting:
            raise ValueError(f"it was played with {name} {log[name]!r} instead of {setting!r}")


def _require_levels(rounds: list[Mapping[str, Any]], task: Task) -> None:
    levels = [played["level"] for played in rounds]
    if levels != list(range(1, len(levels) + 1)) or len(levels) > task.rounds:
        raise ValueError(f"its levels are {levels}")


def _score(points: object) -> int:
    if type(points) is not int or not 0 <= points <= HIGHEST_SCORE:
        raise ValueError(f"{points!r} is not a score")

    return points


def _round_half_up(number: float) -> int:
    return math.floor(number + 0.5)
