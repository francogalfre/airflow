import hashlib
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from statistics import fmean

import yaml

from benchmark.arena.catalog import TASKS_BY_ID
from benchmark.arena.exports import HIGHEST_SCORE, read_run
from benchmark.arena.schema import Column, Run


def read_agent(folder: Path) -> Column:
    """Read every log saved for one agent and average the complete runs of each task.

    Args:
        folder: The agent's folder, whose name is the name of the agent.

    Returns:
        The agent's column.

    Raises:
        ValueError: If the folder has no logs, holds the same log twice or one of them is refused.
    """
    paths = sorted(folder.glob("*.json"))
    if not paths:
        raise ValueError(f"{folder} has no saved logs")

    _require_distinct(paths)
    return summarize(folder.resolve().name, [read_run(path) for path in paths])


def summarize(name: str, runs: Sequence[Run]) -> Column:
    """Average the complete runs of each task, and count the ones left out."""
    complete: dict[str, list[int]] = {}
    for run in runs:
        if run.is_complete:
            complete.setdefault(run.task, []).append(run.score)

    return Column(name=name, scores={task: fmean(scores) for task, scores in complete.items()},
                  counts={task: len(scores) for task, scores in complete.items()},
                  incomplete=Counter(run.task for run in runs if not run.is_complete))


def read_references(path: Path) -> list[Column]:
    """Read published scores to compare with: a name for each column, and in it a score for each task.

    Args:
        path: A YAML file that maps each name to its scores by task id.

    Returns:
        One column for each name, in the order of the file.

    Raises:
        ValueError: If a task is unknown or a score is out of range.
    """
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"{path}: expected a name and its scores by task")

    return [_reference(str(name), scores) for name, scores in document.items()]


def _reference(name: str, scores: object) -> Column:
    if not isinstance(scores, dict) or not scores.keys() <= TASKS_BY_ID.keys():
        raise ValueError(f"{name}: expected scores by task id: {', '.join(TASKS_BY_ID)}")

    if not all(type(score) in (int, float) and 0 <= score <= HIGHEST_SCORE for score in scores.values()):
        raise ValueError(f"{name}: a score goes from 0 to {HIGHEST_SCORE}")

    return Column(name=name, scores=scores, counts={}, incomplete={})


def _require_distinct(paths: Sequence[Path]) -> None:
    seen: dict[str, Path] = {}
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            raise ValueError(f"{path} is a copy of {seen[digest]}")
        seen[digest] = path
